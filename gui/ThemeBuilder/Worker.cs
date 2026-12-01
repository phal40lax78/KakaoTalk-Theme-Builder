using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace KakaoTheme.Gui;

/// <summary>One rendered view: its picture (already read into memory, the worker overwrites the file), its zones,
/// and the worker revision it shows.</summary>
public sealed record Frame(string View, int Rev, int W, int H, BitmapSource? Image, List<Zone> Zones, Dictionary<string, string> Roles,
                           string? Launcher, int Ms);

public sealed record Reply(bool Ok, string? Error, int Rev, JsonObject Json);

public enum WorkerPhase { Off, Starting, Ready, Failed }

/// <summary>The resident Python (kakaotheme/serve.py): one process that keeps Pillow, the fonts and the caches warm.
/// One request is in flight at a time. When it answers, the next one is chosen: an operation that must keep its
/// order (open, put, ...), else one `set` holding the last value of every key edited meanwhile, else the render of
/// the view on screen (the latest wish wins, an older one is never drawn), else, after a quiet moment, a render of
/// the other views so that a switch is instant. Every member runs on the UI thread (the awaits resume there).</summary>
public sealed class Worker
{
    sealed class Req
    {
        public int Id;
        public string Op = "";
        public JsonObject Args = new();
        public TaskCompletionSource<Reply>? Done;
        public string? View;   // set for a render
        public DateTime Sent;
    }

    static readonly TimeSpan ReplyLimit = TimeSpan.FromSeconds(20), HelloLimit = TimeSpan.FromSeconds(60), CrashWindow = TimeSpan.FromSeconds(30);
    const int CrashLimit = 3;
    static readonly string[] PrefetchOrder = ["home", "chat", "lock", "apps"];

    /// <summary>What the worker's hello said it takes and draws.</summary>
    public string[] Exts { get; private set; } = [".png", ".jpg", ".jpeg", ".webp", ".bmp"];
    public string[] ImageKeys { get; private set; } = [];
    public string[] Views { get; private set; } = [];

    public WorkerPhase Phase { get; private set; } = WorkerPhase.Off;
    /// <summary>Why the phone shows a red pill (a render that failed, or a worker that keeps stopping); null when nothing is wrong.</summary>
    public string? Error { get; private set; }
    public int Rev { get; private set; }
    public int RequestsSent { get; private set; }
    public int SetsSent { get; private set; }
    /// <summary>When the oldest edit or view change that has not been answered was made; null when everything on screen is current.</summary>
    public DateTime? WaitSince { get; private set; }

    public event Action<JsonObject>? StateArrived;
    public event Action<Frame>? FrameReady;
    public event Action? StatusChanged;
    public event Action<string>? EditFailed;

    Process? proc;
    bool quitting;
    DateTime startedAt;
    int nextId, revBase;
    Req? inflight;
    readonly List<Req> barrier = [];
    readonly Dictionary<string, JsonNode?> pendingSet = new(), inflightSet = new();
    readonly Dictionary<string, Frame> frames = new();
    readonly Dictionary<string, int> failedAt = new();
    readonly List<DateTime> exits = [];
    readonly Queue<string> ring = new();
    readonly List<TaskCompletionSource> idleWaiters = [];
    TaskCompletionSource? helloDone;
    string wanted = "home";
    string? also;
    bool prefetchOn;
    string? docWork, docSaved, docHandmade;
    bool docDirty;

    readonly DispatcherTimer quiet = new() { Interval = TimeSpan.FromMilliseconds(400) };
    readonly DispatcherTimer watchdog = new() { Interval = TimeSpan.FromSeconds(1) };

    public Worker()
    {
        quiet.Tick += (_, _) => { quiet.Stop(); prefetchOn = true; Pump(); };
        watchdog.Tick += (_, _) => Watch();
    }

    public string StderrTail => string.Join("\n", ring);

    public Frame? FrameOf(string view) => frames.GetValueOrDefault(view);

    /// <summary>True when the frame shows every edit made so far.</summary>
    public bool IsCurrent(Frame f) => f.Rev >= Rev;

    // ---- the process ----

    /// <summary>Starts the process; completes when its hello came, or when it could not be started (check Phase).</summary>
    public Task Start()
    {
        quitting = false;
        helloDone = new(TaskCreationOptions.RunContinuationsAsynchronously);
        watchdog.Start();
        Spawn();
        return helloDone.Task;
    }

    void Spawn()
    {
        if (Builder.Root == null) { Fail(Loc.T("err_no_root")); return; }
        SetPhase(WorkerPhase.Starting);
        var psi = new ProcessStartInfo(Builder.Python)
        {
            WorkingDirectory = Builder.Root,
            CreateNoWindow = true,
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardInputEncoding = new UTF8Encoding(false),   // a BOM would spoil the first request line
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
        };
        foreach (var a in new[] { "-I", "-X", "utf8", "-u", Path.Combine(Builder.Root, "kakaotheme", "__main__.py"), "serve" }) psi.ArgumentList.Add(a);
        try { proc = Process.Start(psi)!; }
        catch (Win32Exception) { Fail(Loc.T("err_no_python")); return; }
        startedAt = DateTime.UtcNow;
        _ = ReadOut(proc);
        _ = ReadErr(proc);
    }

    async Task ReadOut(Process p)
    {
        try
        {
            string? line;
            while ((line = await p.StandardOutput.ReadLineAsync()) != null)
                if (p == proc) OnLine(line);
        }
        catch (IOException) { }
        if (p == proc && !quitting) OnExited();
    }

    async Task ReadErr(Process p)
    {
        try
        {
            string? line;
            while ((line = await p.StandardError.ReadLineAsync()) != null)
            {
                ring.Enqueue(line);
                while (ring.Count > 200) ring.Dequeue();
            }
        }
        catch (IOException) { }
    }

    void Write(string line)
    {
        try { proc?.StandardInput.WriteLine(line); }
        catch (Exception ex) when (ex is IOException or ObjectDisposedException or InvalidOperationException) { }   // it ended: OnExited deals with it
    }

    /// <summary>Ends the process now; the exit path restarts it (what the watchdog does, and what a test uses to cut it off).</summary>
    public void Kill()
    {
        try { proc?.Kill(true); }
        catch (Exception ex) when (ex is InvalidOperationException or Win32Exception) { }
    }

    /// <summary>For the end of the application: asks it to quit, then makes sure.</summary>
    public void Shutdown()
    {
        quitting = true;
        watchdog.Stop(); quiet.Stop();
        if (proc == null) return;
        try
        {
            Write("{\"id\":0,\"op\":\"quit\"}");
            proc.StandardInput.Close();
            if (!proc.WaitForExit(1500)) proc.Kill(true);
        }
        catch (Exception ex) when (ex is InvalidOperationException or Win32Exception or IOException) { }
        proc = null;
    }

    void OnExited()
    {
        proc = null;
        var now = DateTime.UtcNow;
        exits.RemoveAll(t => now - t > CrashWindow);
        exits.Add(now);
        if (inflight is { } lost)
        {
            inflight = null;
            foreach (var (k, v) in inflightSet) pendingSet.TryAdd(k, v);   // a newer value of the same key stays
            inflightSet.Clear();
            Answer(lost, new Reply(false, Loc.T("err_worker_lost"), Rev, new JsonObject()));
        }
        if (exits.Count >= CrashLimit)
        {
            var tail = ring.LastOrDefault(l => l.Trim().Length > 0);
            Fail(Loc.T("err_worker_crash") + (tail == null ? "" : " " + tail));
            return;
        }
        Respawn();
    }

    void Respawn()
    {
        // Rev stays where it was and the new process counts from there (revBase), so a picture layer still waiting on
        // the old process's revision is not left above every later frame.
        revBase = Rev;
        frames.Clear();
        failedAt.Clear();
        if (docWork != null)   // every edit was saved in the working copy: the new process takes it up again
            barrier.Insert(0, new Req
            {
                Op = "resume",
                Args = new JsonObject { ["work"] = docWork, ["saved"] = docSaved, ["dirty"] = docDirty, ["handmade"] = docHandmade },
            });
        Spawn();
    }

    void Fail(string message)
    {
        SetPhase(WorkerPhase.Failed);
        Error = message;
        foreach (var r in barrier) Answer(r, new Reply(false, message, Rev, new JsonObject()));   // nobody is left to answer them
        barrier.Clear();
        helloDone?.TrySetResult();
        ReleaseIdle();
        StatusChanged?.Invoke();
    }

    /// <summary>After a failure (the red pill's Retry): forgets the crashes and the failed renders, and tries again.</summary>
    public void Retry()
    {
        Error = null;
        failedAt.Clear();
        if (Phase == WorkerPhase.Failed) { exits.Clear(); Respawn(); }
        Touched();
        Pump();
    }

    void Watch()
    {
        var now = DateTime.UtcNow;
        if (Phase == WorkerPhase.Starting && now - startedAt > HelloLimit) Kill();
        else if (inflight != null && now - inflight.Sent > ReplyLimit) Kill();
    }

    void SetPhase(WorkerPhase p)
    {
        if (Phase == p) return;
        Phase = p;
        StatusChanged?.Invoke();
    }

    // ---- what the GUI asks ----

    /// <summary>An operation that keeps its place in line (open, create, put, preset, save...).</summary>
    public Task<Reply> Request(string op, JsonObject? args = null)
    {
        // Failed: nobody will ever send it (Fail already answered the ones in line), so answer now; Retry starts afresh.
        if (Phase == WorkerPhase.Failed) return Task.FromResult(new Reply(false, Error, Rev, new JsonObject()));
        var r = new Req { Op = op, Args = args ?? new JsonObject(), Done = new(TaskCreationOptions.RunContinuationsAsynchronously) };
        barrier.Add(r);
        Touched();
        Pump();
        return r.Done.Task;
    }

    /// <summary>An edit of one form key; several made while a request is out leave as one `set`, the last value of each key.</summary>
    public void Set(string key, JsonNode? value) => SetMany([(key, value)]);

    /// <summary>Edits that belong together (removing the bubble picture and going back to the drawn style): they join the
    /// waiting `set` before anything is sent, so the worker never holds half of them.</summary>
    public void SetMany(IEnumerable<(string key, JsonNode? value)> edits)
    {
        foreach (var (k, v) in edits) pendingSet[k] = v?.DeepClone();
        Touched();
        Pump();
    }

    /// <summary>The value of an edit that the form does not hold yet, if there is one.</summary>
    public bool TryPending(string key, out JsonNode? value) => pendingSet.TryGetValue(key, out value) || inflightSet.TryGetValue(key, out value);

    public bool EditsPending => barrier.Count > 0 || pendingSet.Count > 0 || inflight is { View: null };

    /// <summary>Completes when no edit is waiting or on its way (renders do not count).</summary>
    public Task Idle()
    {
        if (!EditsPending) return Task.CompletedTask;
        var t = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        idleWaiters.Add(t);
        return t.Task;
    }

    /// <summary>The view on screen. Only this one is asked for at once, so a switch made while another render runs is not queued behind it.</summary>
    public void Want(string view)
    {
        wanted = view;
        Error = null;
        Touched();
        Pump();
    }

    /// <summary>A second view kept current beside the one on screen (the bubbles sheet under the Fine-tune editor, which
    /// must follow a drag); null when there is none. It is asked for right after the view on screen, before any prefetch.</summary>
    public void Also(string? view)
    {
        also = view;
        Pump();
    }

    void Touched()
    {
        prefetchOn = false;
        quiet.Stop();
        quiet.Start();
        UpdateWait();
    }

    // ---- the queue ----

    bool NeedView(string v) =>
        docWork != null && !(failedAt.TryGetValue(v, out var f) && f == Rev) && !(frames.TryGetValue(v, out var fr) && fr.Rev >= Rev);

    bool Busy => barrier.Count > 0 || pendingSet.Count > 0 || (inflight != null && (inflight.View == null || inflight.View == wanted)) || NeedView(wanted);

    void UpdateWait()
    {
        var b = Phase != WorkerPhase.Failed && Busy;
        if (b && WaitSince == null) { WaitSince = DateTime.UtcNow; StatusChanged?.Invoke(); }
        else if (!b && WaitSince != null) { WaitSince = null; StatusChanged?.Invoke(); }
    }

    void ReleaseIdle()
    {
        if (EditsPending && Phase != WorkerPhase.Failed) return;
        var w = idleWaiters.ToArray();
        idleWaiters.Clear();
        foreach (var t in w) t.TrySetResult();
    }

    void Pump()
    {
        if (inflight == null && Phase == WorkerPhase.Ready)
        {
            Req? next = null;
            if (barrier.Count > 0) { next = barrier[0]; barrier.RemoveAt(0); }
            else if (pendingSet.Count > 0)
            {
                var values = new JsonObject();
                foreach (var (k, v) in pendingSet) { values[k] = v?.DeepClone(); inflightSet[k] = v; }
                pendingSet.Clear();
                next = new Req { Op = "set", Args = new JsonObject { ["values"] = values } };
                SetsSent++;
            }
            else if (NeedView(wanted)) next = new Req { Op = "view", View = wanted, Args = new JsonObject { ["view"] = wanted } };
            else if (also != null && NeedView(also)) next = new Req { Op = "view", View = also, Args = new JsonObject { ["view"] = also } };
            else if (prefetchOn)
            {
                var v = PrefetchOrder.FirstOrDefault(x => x != wanted && Views.Contains(x) && NeedView(x));
                if (v != null) next = new Req { Op = "view", View = v, Args = new JsonObject { ["view"] = v } };
            }
            if (next != null) Send(next);
        }
        UpdateWait();
        ReleaseIdle();
    }

    void Send(Req r)
    {
        r.Id = ++nextId;
        r.Sent = DateTime.UtcNow;
        inflight = r;
        RequestsSent++;
        var o = new JsonObject { ["id"] = r.Id, ["op"] = r.Op };
        foreach (var (k, v) in r.Args) o[k] = v?.DeepClone();
        Write(o.ToJsonString());
    }

    void OnLine(string line)
    {
        JsonObject? o;
        try { o = JsonNode.Parse(line) as JsonObject; }
        catch (JsonException) { o = null; }
        if (o == null) { ring.Enqueue("stdout: " + line); return; }
        if (Str(o["op"]) == "hello") { OnHello(o); return; }

        var req = inflight;
        if (req == null || !(o["id"] is JsonValue iv && iv.TryGetValue<int>(out var id) && id == req.Id)) return;   // the answer to a request given up on
        inflight = null;
        var ok = o["ok"] is JsonValue ov && ov.TryGetValue<bool>(out var b) && b;
        if (o["rev"] is JsonValue rv && rv.TryGetValue<int>(out var rev)) Rev = revBase + rev;
        var reply = new Reply(ok, Str(o["error"]), Rev, o);

        if (req.Op == "set") inflightSet.Clear();   // before the state arrives, so a control reads the stored value
        if (ok && o["state"] is JsonObject st)
        {
            docWork = Str(st["work"]);
            docSaved = Str(st["dir"]);
            docHandmade = Str(st["handmade_source"]);
            docDirty = st["dirty"] is JsonValue dv && dv.TryGetValue<bool>(out var d) && d;
            StateArrived?.Invoke(st);
        }

        if (req.View != null) OnFrame(req, reply);
        else
        {
            if (!ok && req.Done == null) EditFailed?.Invoke(reply.Error ?? "");   // a set or a replayed resume: nobody awaits it
            if (ok) Touched();   // the document changed: whatever was drawn is old, and the quiet time starts again
            Answer(req, reply);
        }
        Pump();
    }

    static void Answer(Req r, Reply reply) => r.Done?.TrySetResult(reply);

    void OnHello(JsonObject o)
    {
        Exts = Strs(o["exts"]) is { Length: > 0 } e ? e : Exts;
        ImageKeys = Strs(o["image_keys"]);
        Views = Strs(o["views"]);
        SetPhase(WorkerPhase.Ready);
        helloDone?.TrySetResult();
        Pump();
    }

    void OnFrame(Req req, Reply reply)
    {
        var o = reply.Json;
        Frame? f = null;
        if (reply.Ok)
        {
            // Read the picture now: the next render of this view overwrites the file.
            var img = Ui.Load(Str(o["image"]));
            var roles = new Dictionary<string, string>();
            if (o["roles"] is JsonObject ro) foreach (var (k, v) in ro) if (Str(v) is { } hex) roles[k] = hex;
            if (img != null)
                f = new Frame(req.View!, reply.Rev, Int(o["w"]), Int(o["h"]), img, Zones.Parse(o["zones"]), roles, Str(o["launcher"]), Int(o["ms"]));
        }
        if (f == null)
        {
            failedAt[req.View!] = Rev;   // the same revision is not asked again; an edit or Retry is
            if (req.View == wanted) { Error = reply.Error ?? Loc.T("err_bad_reply"); StatusChanged?.Invoke(); }
            return;
        }
        frames[f.View] = f;
        if (f.View == wanted && Error != null) { Error = null; StatusChanged?.Invoke(); }
        FrameReady?.Invoke(f);
    }

    static string? Str(JsonNode? n) => n is JsonValue v && v.TryGetValue<string>(out var s) ? s : null;

    static int Int(JsonNode? n) => n is JsonValue v && v.TryGetValue<int>(out var i) ? i : 0;

    static string[] Strs(JsonNode? n) => n is JsonArray a ? a.Select(Str).OfType<string>().ToArray() : [];
}
