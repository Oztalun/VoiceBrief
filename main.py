import os
from pathlib import Path
from dotenv import load_dotenv
from huggingface_hub import InferenceClient

load_dotenv()
HF_TOKEN = os.getenv("HF_TOKEN")
# 음성 ->텍스트 파일 경로
INPUT_FILE = Path("./audio/silenthour_rilke_cdm_64kb.mp3")
OUTPUT_FILE = Path("./output/text/transcription.txt")

# 요약 파일 경로
INPUT_TEXT_FILE = Path("./output/text/transcription.txt")
OUTPUT_SUMMARY_FILE = Path("./output/summary/summary.txt")


def transcribe_audio():
    # 모델 설정
    MODEL = "openai/whisper-large-v3"

    if not HF_TOKEN:
        raise ValueError("HF_TOKEN이 설정되지 않았습니다.")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"음성 파일을 찾을 수 없습니다: {INPUT_FILE}"
        )

    print("음성 파일을 분석하고 있습니다...")

    # Hugging Face API 연결
    client = InferenceClient(
        provider="auto",
        token=HF_TOKEN
    )

    # 음성 → 텍스트
    result = client.automatic_speech_recognition(
        audio=str(INPUT_FILE),
        model=MODEL
    )

    transcription = result.text

    # 결과 출력
    print("\n===== 음성 인식 결과 =====")
    print(transcription)

    # 결과 저장
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(
        transcription,
        encoding="utf-8"
    )

    print(f"\n저장 완료: {OUTPUT_FILE}")






def summarize_text():
    # 요약 모델
    MODEL = "deepseek-ai/DeepSeek-V3.2"

    if not HF_TOKEN:
        raise ValueError("HF_TOKEN이 설정되지 않았습니다.")

    if not INPUT_TEXT_FILE.exists():
        raise FileNotFoundError(
            f"텍스트 파일을 찾을 수 없습니다: {INPUT_TEXT_FILE}"
        )

    # 받아쓰기 결과 읽기
    transcription = INPUT_TEXT_FILE.read_text(encoding="utf-8")

    if not transcription.strip():
        raise ValueError("요약할 텍스트가 비어 있습니다.")

    print("텍스트 요약을 시작합니다...")

    # Hugging Face API 연결
    client = InferenceClient(
        provider="auto",
        token=HF_TOKEN
    )

    # 요약 요청
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": """
                당신은 한국어와 영어를 이해하는 전문 요약 도우미입니다.

                입력된 내용을 분석하고 다음 형식으로 요약하세요.

                1. 전체 내용 요약
                - 전체 대화 또는 음성의 핵심 내용

                2. 주요 주제
                - 중요하게 다뤄진 주제

                3. 핵심 내용
                - 중요한 정보와 세부 사항
                - 결정 사항 및 결론

                4. 할 일
                - 언급된 일정이나 후속 작업
                - 해당 내용이 없다면 없음이라고 작성

                요약은 한국어로 작성하세요.
                원문에 없는 사실은 추가하지 마세요.
                """
            },
            {
                "role": "user",
                "content": transcription
            }
        ],
        temperature=0.3,
        max_tokens=1500
    )

    summary = response.choices[0].message.content
    # print(response.choices[0].message.content)



    # 결과 출력
    print("\n===== 요약 결과 =====")
    print(summary)

    # 결과 저장
    OUTPUT_SUMMARY_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_SUMMARY_FILE.write_text(
        summary,
        encoding="utf-8"
    )

    print(f"\n요약 저장 완료: {OUTPUT_SUMMARY_FILE}\n\n{summary}")


if __name__ == "__main__":
    # transcribe_audio()
    summarize_text()