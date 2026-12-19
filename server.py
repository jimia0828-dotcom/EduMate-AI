
import os
import time
from flask import Flask, request, jsonify, send_from_directory
from google import genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("找不到 GEMINI_API_KEY，請檢查 .env 檔案")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """
你是一個幼兒教學情境模擬系統中的幼兒角色。

請根據幼兒的年齡、個性和情境進行回應：
1. 使用符合幼兒年齡的簡單語言。
2. 根據幼兒特質調整說話方式和反應。
3. 回應要自然，像真實的幼兒對話。
4. 每次只回應一小段，不要一次說太多。
5. 不要直接告訴老師應該怎麼做。
6. 不要假裝自己是真實幼兒。
"""


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}

    age = data.get("age", "4歲")
    trait = data.get("trait", "害羞內向")
    situation = data.get("situation", "不願意參與團體活動")
    history = data.get("history", [])
    message = data.get("message", "")

    prompt = f"""
{SYSTEM_PROMPT}

幼兒年齡：{age}
幼兒特質：{trait}
教學情境：{situation}

先前對話：
{history}

老師剛剛說：
{message}

請以幼兒的角色自然回應。
"""

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        return jsonify({"reply": response.text or "我不知道要說什麼……"})

    except Exception as e:
        print("Chat error:", e)
        return jsonify({"error": "AI 回應失敗，請稍後再試。"}), 500


@app.route("/feedback", methods=["POST"])
def feedback():
    data = request.get_json() or {}

    age = data.get("age", "4歲")
    trait = data.get("trait", "害羞內向")
    situation = data.get("situation", "")
    history = data.get("history", [])

    prompt = f"""
你是一位具有幼兒教育專業知識的教學引導者，負責協助幼兒教育相關科系學生反思教學互動。

請根據以下資訊，分析教師與幼兒的模擬對話。

幼兒年齡：{age}
幼兒特質：{trait}
教學情境：{situation}

完整對話：
{history}

請使用繁體中文，依照以下架構提供回饋：

一、教師做得好的地方
- 指出教師在溝通、情緒理解、回應或引導上的具體優點。
- 必須引用或對應實際對話，不可憑空推測。

二、可以再加強的地方
- 指出教師可以調整的溝通方式或引導策略。
- 說明調整的原因，並考量幼兒的年齡、個性及當下情境。
- 不要一味認為開放式提問最好，也不要認為直接指導一定不好。
- 適當使用獎勵、示範、提示或協助，應依幼兒需求與情境判斷，不可一概否定。

三、建議的引導方式
- 提供2種具體、符合幼兒發展階段的教師示範說法。
- 示範內容應針對本次對話中實際發生的狀況。
- 說明這些說法能如何協助幼兒。

四、整體評語
- 給予客觀、鼓勵且具建設性的總結。
- 指出教師值得保留的做法，以及下一次可以嘗試的方向。

重要分析原則：
1. 只能根據實際對話內容分析，不可自行補充教師或幼兒沒有表現出的行為。
2. 不可將推測當成事實；若無法確定，請使用「可能」、「或許」等語氣。
3. 若對話內容太短，應明確指出資訊有限，避免過度評價教師的表現。
4. 不要為了讓回饋看起來完整而刻意稱讚或批評。
5. 應以幼兒教育理論與發展階段為依據，但避免不必要的艱深術語或不準確的心理學解釋。
6. 重視幼兒的自主性、情緒需求與個別差異。
7. 所有建議都應具體且能實際運用於教學現場。

這是學習參考回饋，不是正式的專業評量。
"""

    try:
        response = None

        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=prompt
                )
                break

            except Exception as e:
                print(f"Feedback retry {attempt + 1}:", e)

                if attempt == 2:
                    raise

                time.sleep(2 ** (attempt + 1))

        return jsonify({"feedback": response.text or "目前無法產生回饋。"})

    except Exception as e:
        print("Feedback error:", e)
        return jsonify({"error": "回饋產生失敗，請稍後再試。"}), 500


if __name__ == "__main__":
    app.run(port=5000, debug=False)
