# VoiceBrief

음성 파일을 올리거나 브라우저에서 직접 녹음하면 텍스트로 변환하고 한국어로 요약해 주는 Flask 웹 앱입니다. 변환과 요약에는 Hugging Face Inference API를 사용합니다.

## 기능
- **음성 → 텍스트 변환**: mp3, wav, flac, m4a, ogg, webm 지원 (최대 25MB)
- **한국어 요약**: 전체 내용 요약, 주요 주제, 핵심 내용, 할 일의 4개 항목으로 정리
- **텍스트 수정 후 재요약**: 변환된 텍스트를 고치거나 직접 붙여 넣어 요약 가능
- **파일 업로드**: 끌어다 놓기 또는 클릭으로 선택하고, 올린 음성을 화면에서 바로 재생
- **음성 녹음**: 마이크로 최대 13분까지 녹음하고, 들어본 뒤 변환 (브라우저의 마이크 권한 필요)
- **결과 저장**: 복사 및 txt 다운로드 버튼 제공, `output/` 폴더에 자동 저장

## 파일 구성
```
├── main.py            # 음성 변환, 요약 함수 (Hugging Face API 호출)
├── play.py            # Flask 서버와 웹 화면
├── requirements.txt   # 필요한 패키지 목록
├── images/            # README용 실행 화면
├── .env               # HF 토큰 (직접 생성, Git 제외)
└── output/            # 실행하면 자동 생성 (결과 파일은 Git 제외)
    ├── text/          # 변환된 텍스트
    └── summary/       # 요약 결과
```


## 설치

Python 3.14.6에서 개발했습니다.

### Windows PowerShell

<details open>
<summary>Windows PowerShell</summary>

```powershell
git clone https://github.com/Oztalun/VoiceBrief.git
cd VoiceBrief
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

</details>

### Windows Bash

<details>
<summary>Windows Bash (Git Bash)</summary>

```bash
git clone https://github.com/Oztalun/VoiceBrief.git
cd VoiceBrief
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

</details>

### macOS

<details>
<summary>macOS (Terminal)</summary>

```bash
git clone https://github.com/Oztalun/VoiceBrief.git
cd VoiceBrief
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

</details>


## HF 토큰 설정 (HF_TOKEN)
1. [Hugging Face 토큰 설정](https://huggingface.co/settings/tokens)에서 Inference Providers 호출 권한이 있는 토큰을 발급합니다.
2. 프로젝트 폴더에 `.env` 파일을 만들고 토큰을 입력합니다.

```env
HF_TOKEN=발급받은_토큰
```

> `.env`는 `.gitignore`에 등록되어 있습니다. 토큰을 코드나 GitHub에 올리지 마세요.

## 실행
```powershell
python play.py
```

브라우저에서 http://127.0.0.1:5000 에 접속한 뒤 음성 파일을 선택하거나 **녹음하기**로 녹음하고 **변환하고 요약하기**를 누릅니다.

<details>
<summary>웹 화면 없이 main.py만 실행하기</summary>

`python main.py`는 현재 **요약만** 실행하며, `output/text/transcription.txt`가 있어야 합니다.
음성 변환부터 하려면 `main.py`의 `INPUT_FILE` 경로에 음성 파일을 두고, 맨 아래 `# transcribe_audio()`의 주석을 해제하세요.

</details>

## 동작 흐름도 (Flowchart)
```mermaid
flowchart TD
    A[음성 파일 선택 또는 녹음] --> B{형식과 크기 확인}
    B -- 지원하지 않음 --> X[오류 메시지 표시]
    B -- 통과 --> C[Whisper로 음성을 텍스트로 변환]
    C --> D[output/text에 저장하고 화면에 표시]
    D --> E{인식된 내용이 있는가?}
    E -- 없음 --> X
    E -- 있음 --> F[DeepSeek으로 한국어 요약]
    T[텍스트 수정 또는 직접 입력] --> F
    F --> G[output/summary에 저장하고 화면에 표시]
    G --> H[복사 또는 txt 다운로드]
```

## 실행 화면
**첫 화면**

![첫 화면](images/main.png)

**변환 및 요약 결과** (릴케의 시 "Silent Hour" 영어 낭독 음성)

![변환 및 요약 결과](images/result.png)

## 사용 모델
| 용도 | 모델 |
| --- | --- |
| 음성 → 텍스트 | [openai/whisper-large-v3](https://huggingface.co/openai/whisper-large-v3) |
| 텍스트 요약 | [deepseek-ai/DeepSeek-V3.2](https://huggingface.co/deepseek-ai/DeepSeek-V3.2) |

두 모델 모두 `huggingface_hub`의 `InferenceClient`(`provider="auto"`)로 호출하므로 모델을 내려받을 필요가 없습니다.
