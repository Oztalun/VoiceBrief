"""음성 파일을 텍스트로 변환하고 요약하는 웹 화면 (Flask)

실행: python play.py  ->  http://127.0.0.1:5000
변환/요약 기능은 main.py의 함수를 그대로 사용합니다.
"""
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, request

import main

# 윈도우 콘솔(cp949)이 표현하지 못하는 글자를 print할 때 오류가 나지 않도록 설정
sys.stdout.reconfigure(errors="replace")

BASE_DIR = Path(__file__).resolve().parent
TEXT_DIR = BASE_DIR / "output" / "text"
SUMMARY_DIR = BASE_DIR / "output" / "summary"
ALLOWED = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".webm"}
MAX_MB = 25

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

# main.py는 파일 경로를 전역 변수로 쓰므로, 한 번에 한 작업만 실행한다
main_lock = Lock()


def clean_name(name):
    """파일 이름으로 안전한 글자(한글, 영문, 숫자, _, -)만 남긴다"""
    return re.sub(r"[^\w-]+", "_", name)[:100].strip("_") or "audio"


def new_name(stem):
    return f"{clean_name(stem)[:60]}_{datetime.now():%Y%m%d_%H%M%S}"


@app.get("/")
def index():
    return PAGE


@app.post("/api/transcribe")
def transcribe():
    file = request.files.get("audio")
    if not file or not file.filename:
        return jsonify(error="음성 파일을 선택해 주세요."), 400

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED:
        return jsonify(error=f"지원하지 않는 형식입니다. ({', '.join(sorted(ALLOWED))})"), 400

    name = new_name(Path(file.filename).stem)
    output = TEXT_DIR / f"{name}.txt"

    # 업로드 파일은 변환이 끝나면 자동으로 삭제된다
    with tempfile.TemporaryDirectory() as tmp:
        audio_path = Path(tmp) / f"audio{suffix}"
        file.save(audio_path)
        with main_lock:
            main.INPUT_FILE = audio_path
            main.OUTPUT_FILE = output
            main.transcribe_audio()

    return jsonify(name=name, text=output.read_text(encoding="utf-8").strip())


@app.post("/api/summarize")
def summarize():
    data = request.get_json()
    text = str(data.get("text") or "").strip()
    if not text:
        return jsonify(error="요약할 텍스트가 없습니다."), 400

    name = clean_name(str(data.get("name") or "")) if data.get("name") else new_name("text")
    text_file = TEXT_DIR / f"{name}.txt"
    output = SUMMARY_DIR / f"{name}.txt"

    # 화면에서 수정한 내용까지 저장한 뒤 요약한다
    text_file.parent.mkdir(parents=True, exist_ok=True)
    text_file.write_text(text, encoding="utf-8")
    with main_lock:
        main.INPUT_TEXT_FILE = text_file
        main.OUTPUT_SUMMARY_FILE = output
        main.summarize_text()

    return jsonify(name=name, summary=output.read_text(encoding="utf-8").strip())


@app.errorhandler(413)
def too_large(_):
    return jsonify(error=f"파일이 너무 큽니다. {MAX_MB}MB 이하만 가능합니다."), 413


@app.errorhandler(Exception)
def handle_error(e):
    code = getattr(e, "code", None)
    if isinstance(code, int) and 400 <= code < 500:  # 404 등 일반 HTTP 오류
        return jsonify(error=str(e)), code
    app.logger.exception("처리 중 오류")
    return jsonify(error=f"처리 중 오류가 발생했습니다: {e}"), 500


PAGE = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>음성 변환 · 요약</title>
<style>
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  body { margin: 0; background: #f3f5f4; color: #1d2723; line-height: 1.6;
         font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; }
  main { max-width: 1080px; margin: 0 auto; padding: 40px 20px; }
  h1 { margin: 0; font-size: 26px; }
  h2 { margin: 0; font-size: 17px; }
  .sub { margin: 4px 0 24px; color: #5c6963; }
  .card { background: #fff; border: 1px solid #dbe1de; border-radius: 10px; padding: 20px; }
  .drop { display: block; padding: 28px; text-align: center; cursor: pointer;
          border: 2px dashed #aebbb5; border-radius: 8px; overflow-wrap: anywhere; }
  .drop:hover, .drop.over, .drop:focus-within { border-color: #14694f; background: #eff7f3; }
  .drop small { display: block; color: #5c6963; }
  .drop input { position: absolute; opacity: 0; width: 1px; height: 1px; }
  audio { width: 100%; margin-top: 14px; }
  .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .actions { margin-top: 16px; }
  button { font: inherit; padding: 8px 16px; border-radius: 6px; cursor: pointer;
           border: 1px solid #c3cdc8; background: #fff; color: inherit; }
  button.primary { background: #14694f; border-color: #14694f; color: #fff; font-weight: bold; }
  button.small { padding: 3px 10px; font-size: 13px; }
  button.recording { background: #b3261e; border-color: #b3261e; color: #fff; font-weight: bold; }
  button:disabled { opacity: .45; cursor: not-allowed; }
  button:focus-visible { outline: 3px solid #8cc9b3; }
  #status { color: #14694f; }
  #status.error { color: #b3261e; overflow-wrap: anywhere; }
  .results { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .results .card { display: flex; flex-direction: column; min-width: 0; }
  .head { justify-content: space-between; margin-bottom: 12px; }
  textarea, #summary { width: 100%; height: 420px; overflow: auto; margin: 0; padding: 14px;
          font: inherit; color: inherit; background: #fafbfa; border: 1px solid #dbe1de; border-radius: 6px; }
  textarea { resize: vertical; }
  #summary { overflow-wrap: anywhere; }
  #summary h3 { font-size: 16px; margin: 14px 0 4px; }
  #summary h3:first-child { margin-top: 0; }
  #summary p { margin: 4px 0; }
  .empty { color: #5c6963; }
  @media (max-width: 760px) { .results { grid-template-columns: 1fr; } textarea, #summary { height: 300px; } }
</style>
</head>
<body>
<main>
  <h1>음성 변환 · 요약</h1>
  <p class="sub">음성 파일을 올리거나 직접 녹음하면 텍스트로 바꾸고 한국어로 요약합니다.</p>

  <section class="card">
    <label class="drop" id="drop">
      <input type="file" id="file" accept=".mp3,.wav,.flac,.m4a,.ogg,.webm">
      <strong id="fileName">파일을 끌어다 놓거나 클릭해서 선택하세요</strong>
      <small>mp3, wav, flac, m4a, ogg, webm · 최대 __MAX_MB__MB</small>
    </label>
    <audio id="player" controls hidden></audio>
    <div class="row actions">
      <button id="record">녹음하기</button>
      <button class="primary" id="run" disabled>변환하고 요약하기</button>
      <span id="status" role="status"></span>
    </div>
  </section>

  <div class="results">
    <section class="card">
      <div class="row head">
        <h2>변환된 텍스트</h2>
        <div class="row">
          <button class="small" data-copy="text">복사</button>
          <button class="small" data-save="text">저장</button>
        </div>
      </div>
      <textarea id="text" aria-label="변환된 텍스트" placeholder="변환 결과가 여기에 나옵니다. 텍스트를 직접 붙여 넣고 요약할 수도 있습니다."></textarea>
      <div class="row actions"><button id="again" disabled>이 텍스트로 요약하기</button></div>
    </section>
    <section class="card">
      <div class="row head">
        <h2>요약</h2>
        <div class="row">
          <button class="small" data-copy="summary">복사</button>
          <button class="small" data-save="summary">저장</button>
        </div>
      </div>
      <div id="summary" tabindex="0"><p class="empty">요약 결과가 여기에 나옵니다.</p></div>
    </section>
  </div>
</main>

<script>
const $ = id => document.getElementById(id);
const MAX_MB = __MAX_MB__;
const RATE = 16000;  // Whisper가 사용하는 샘플레이트
const MAX_RECORD_SEC = Math.floor((MAX_MB - 1) * 1024 * 1024 / (RATE * 2));  // WAV가 업로드 제한을 넘지 않는 길이
let file = null, name = "", summary = "", busy = false, timer = null, recorder = null;

function refresh() {
  $("record").disabled = busy;
  $("record").textContent = recorder ? "녹음 중지" : "녹음하기";
  $("record").classList.toggle("recording", !!recorder);
  $("run").disabled = busy || !!recorder || !file;
  $("again").disabled = busy || !!recorder || !$("text").value.trim();
  $("file").disabled = busy || !!recorder;
  $("text").readOnly = busy;
  document.querySelectorAll("[data-copy],[data-save]").forEach(b => {
    b.disabled = !content(b.dataset.copy || b.dataset.save).trim();
  });
}
const content = kind => kind === "text" ? $("text").value : summary;

function setStatus(message, isError = false) {
  clearInterval(timer);
  $("status").textContent = message;
  $("status").classList.toggle("error", isError);
}
function startStatus(message) {
  const start = Date.now();
  setStatus(message);
  timer = setInterval(() => {
    $("status").textContent = `${message} ${Math.floor((Date.now() - start) / 1000)}초`;
  }, 1000);
}

function choose(f) {
  if (!f || busy || recorder) return;
  if (f.size > MAX_MB * 1024 * 1024) return setStatus(`파일이 너무 큽니다. ${MAX_MB}MB 이하만 가능합니다.`, true);
  file = f;
  $("fileName").textContent = f.name;
  if ($("player").src) URL.revokeObjectURL($("player").src);
  $("player").src = URL.createObjectURL(f);
  $("player").hidden = false;
  setStatus("");
  refresh();
}

// 브라우저마다 녹음 형식(webm, mp4)이 달라서 16kHz 모노 WAV로 통일한다
async function toWav(blob) {
  const audio = await new OfflineAudioContext(1, 1, RATE).decodeAudioData(await blob.arrayBuffer());
  const channels = Array.from({ length: audio.numberOfChannels }, (_, i) => audio.getChannelData(i));
  const size = audio.length * 2;
  const view = new DataView(new ArrayBuffer(44 + size));
  const write = (pos, s) => [...s].forEach((c, i) => view.setUint8(pos + i, c.charCodeAt(0)));
  write(0, "RIFF"); view.setUint32(4, 36 + size, true); write(8, "WAVEfmt ");
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true); view.setUint32(28, RATE * 2, true);
  view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  write(36, "data"); view.setUint32(40, size, true);
  for (let i = 0; i < audio.length; i++) {
    const sample = channels.reduce((sum, c) => sum + c[i], 0) / channels.length;
    view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, sample)) * 32767, true);
  }
  return new File([view], "녹음.wav", { type: "audio/wav" });
}

async function startRecording() {
  if (!navigator.mediaDevices || !window.MediaRecorder)
    throw new Error("이 브라우저나 주소에서는 녹음할 수 없습니다. http://127.0.0.1:5000 으로 접속했는지 확인하세요.");
  setStatus("마이크 권한을 확인하고 있습니다...");
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch (e) {
    throw new Error(e.name === "NotAllowedError" ? "마이크 권한이 거부되었습니다. 브라우저 설정에서 허용해 주세요."
      : e.name === "NotFoundError" ? "연결된 마이크가 없습니다."
      : `마이크를 사용할 수 없습니다: ${e.message}`);
  }
  let limit;
  try {
    const rec = new MediaRecorder(stream), chunks = [];
    rec.ondataavailable = e => chunks.push(e.data);
    // 중지 버튼, 시간 제한, 마이크 연결 끊김 모두 여기로 온다
    rec.onstop = async () => {
      clearTimeout(limit);
      stream.getTracks().forEach(t => t.stop());
      recorder = null;
      let wav = null;
      await work(async () => {
        setStatus("녹음을 정리하고 있습니다...");
        try { wav = await toWav(new Blob(chunks, { type: rec.mimeType })); }
        catch { throw new Error("녹음된 내용을 읽을 수 없습니다. 다시 녹음해 주세요."); }
      });
      if (!wav) return;
      choose(wav);
      if (file === wav) setStatus("녹음했습니다. 들어본 뒤 변환하고 요약하기를 누르세요.");
    };
    rec.start();
    recorder = rec;
    limit = setTimeout(() => rec.state !== "inactive" && rec.stop(), MAX_RECORD_SEC * 1000);
  } catch (e) {
    stream.getTracks().forEach(t => t.stop());
    throw e;
  }
  $("player").pause();
  startStatus(`녹음하고 있습니다... (최대 ${Math.floor(MAX_RECORD_SEC / 60)}분)`);
}

async function post(url, options) {
  let res;
  try { res = await fetch(url, { method: "POST", ...options }); }
  catch { throw new Error("서버에 연결할 수 없습니다. play.py가 실행 중인지 확인하세요."); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `요청 실패 (${res.status})`);
  return data;
}

// 모델이 쓰는 간단한 마크다운(제목, 굵게)만 표시한다. textContent를 써서 HTML은 실행되지 않는다.
function showSummary(text) {
  summary = text;
  const box = $("summary");
  box.replaceChildren();
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line || /^-{3,}$/.test(line)) continue;
    const heading = /^#{1,6}\s+/.test(line) || (/^(\*\*)?\d+\.\s/.test(raw) && line.length < 30);
    const el = document.createElement(heading ? "h3" : "p");
    const indent = raw.length - raw.trimStart().length;
    if (!heading) el.style.paddingLeft = Math.min(indent, 12) * 5 + "px";
    const body = line.replace(/^#{1,6}\s+/, "").replace(/^[-*]\s+/, "• ");
    body.split("**").forEach((part, i) => {
      const node = document.createElement(i % 2 ? "strong" : "span");
      node.textContent = part;
      el.append(node);
    });
    box.append(el);
  }
  box.scrollTop = 0;
}

async function summarize() {
  startStatus("요약하고 있습니다...");
  const data = await post("/api/summarize", {
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, text: $("text").value }),
  });
  name = data.name;
  showSummary(data.summary);
  setStatus("완료했습니다. output 폴더에도 저장했습니다.");
}

async function work(task) {
  busy = true; refresh();
  try { await task(); }
  catch (e) { setStatus(e.message, true); }
  finally { busy = false; refresh(); }
}

$("run").onclick = () => work(async () => {
  name = ""; $("text").value = ""; showSummary("");
  startStatus("음성을 텍스트로 변환하고 있습니다...");
  const form = new FormData();
  form.append("audio", file);
  const data = await post("/api/transcribe", { body: form });
  name = data.name;
  $("text").value = data.text;
  if (!data.text) throw new Error("음성에서 인식된 내용이 없습니다.");
  await summarize();
});
$("record").onclick = () => {
  if (!recorder) return work(startRecording);
  if (recorder.state !== "inactive") recorder.stop();
};
$("again").onclick = () => work(summarize);
$("text").oninput = refresh;
$("file").onchange = e => choose(e.target.files[0]);

const drop = $("drop");
// 영역 밖에 놓아도 브라우저가 파일을 열어 화면이 사라지지 않게 한다
for (const type of ["dragover", "drop"]) window.addEventListener(type, e => e.preventDefault());
drop.ondragover = () => drop.classList.add("over");
drop.ondragleave = () => drop.classList.remove("over");
drop.ondrop = e => { drop.classList.remove("over"); choose(e.dataTransfer.files[0]); };

document.querySelectorAll("[data-copy]").forEach(b => b.onclick = async () => {
  await navigator.clipboard.writeText(content(b.dataset.copy));
  b.textContent = "복사됨";
  setTimeout(() => b.textContent = "복사", 1200);
});
document.querySelectorAll("[data-save]").forEach(b => b.onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content(b.dataset.save)], { type: "text/plain" }));
  a.download = `${name || "result"}_${b.dataset.save}.txt`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});
refresh();
</script>
</body>
</html>
""".replace("__MAX_MB__", str(MAX_MB))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
