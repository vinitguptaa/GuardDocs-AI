import json
import os
import re
import urllib.error
import urllib.request

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


CRISIS_PHRASES = ["suicide", "self-harm", "kill myself", "end my life", "hurt myself"]
NEGATIVE_WORDS = {
    "sad",
    "hopeless",
    "anxious",
    "panic",
    "tired",
    "worthless",
    "alone",
    "lonely",
    "depressed",
    "stress",
    "stressed",
    "cry",
    "overwhelmed",
}
POSITIVE_WORDS = {"happy", "better", "calm", "hopeful", "grateful", "relaxed", "good"}
GREETING_WORDS = {"hi", "hii", "hiii", "hello", "hey", "heyy", "namaste", "good morning", "good evening"}
FEELING_WORDS = {
    "sad": "sad",
    "angry": "angry",
    "anxious": "anxious",
    "nervous": "anxious",
    "worried": "worried",
    "stressed": "stressed",
    "stress": "stressed",
    "lonely": "lonely",
    "alone": "alone",
    "tired": "tired",
    "overwhelmed": "overwhelmed",
    "hopeless": "hopeless",
    "confused": "confused",
    "scared": "scared",
    "depressed": "depressed",
}

SYSTEM_PROMPT = """
You are MindCare Assistant, a warm mental health support chatbot inside a student project.
Speak naturally like a kind, thoughtful assistant. Use short paragraphs.
Do not diagnose. Do not claim to be a doctor or therapist.
Give emotional support, grounding techniques, practical next steps, and encourage counsellor support when needed.
If the user might be in immediate danger, tell them to contact local emergency services and a trusted person now.
"""

NLP_KNOWLEDGE_BASE = [
    (
        "hello hi hey namaste good morning good evening",
        "Hi, I am glad you are here. I can listen, help you slow things down, suggest a grounding exercise, or help you decide whether to contact a counsellor. What is on your mind today?",
    ),
    (
        "stress stressed overwhelmed pressure too much",
        "That sounds like a lot to carry. Try this: pause for one minute, relax your shoulders, and take three slow breaths. Then choose only the next tiny step, not the whole problem. If the stress keeps increasing, booking a counsellor session would be a strong next move.",
    ),
    (
        "anxiety anxious panic fear nervous worried",
        "Anxiety can make your body feel unsafe even when you are trying your best. Put both feet on the floor and name five things you can see. Then breathe out slowly, longer than you breathe in. You do not have to solve everything in this moment.",
    ),
    (
        "sleep insomnia cannot sleep tired night",
        "Sleep trouble can make emotions louder. Tonight, try a simple wind-down: dim lights, keep your phone away for 20 minutes, and write one worry on paper so your mind does not have to hold it. If sleep problems continue, please consider professional support.",
    ),
    (
        "lonely alone no one friend isolated",
        "Feeling alone hurts. You deserve connection even if your mind says you should handle it by yourself. Could you message one safe person with a simple line like, 'Can you talk for five minutes?' Small connection still counts.",
    ),
    (
        "study exam college school marks result fail",
        "Academic pressure can feel personal, but your worth is bigger than one result. Try a 15-minute study sprint with one small task. Stop when the timer ends, then decide the next step. Momentum is enough for now.",
    ),
    (
        "depressed hopeless sad crying empty",
        "I am sorry it feels this heavy. You are not weak for feeling this way. Try to stay near someone safe, drink some water, and do one small caring action for your body. If this feeling has lasted many days, please contact a counsellor.",
    ),
    (
        "relax calm breathing exercise grounding",
        "Let us try box breathing: inhale for 4 counts, hold for 4, exhale for 4, and hold for 4. Repeat it three times. If your mind wanders, gently come back to counting.",
    ),
    (
        "motivation confidence failure future",
        "You do not need a perfect mood to begin. Start with one action so small it almost feels easy. Confidence often comes after movement, not before it.",
    ),
    (
        "thank thanks thank you",
        "You are welcome. I am here with you. Keep taking this one step at a time.",
    ),
]


def detect_emotion(message):
    text = message.lower()
    if any(phrase in text for phrase in CRISIS_PHRASES):
        return "crisis"
    if any(word in text for word in NEGATIVE_WORDS):
        return "negative"
    if any(word in text for word in POSITIVE_WORDS):
        return "positive"
    return "neutral"


def get_bot_response(message, history=None):
    emotion = detect_emotion(message)
    if emotion == "crisis":
        return crisis_response(), emotion

    llm_response = generate_with_llm(message, history or [])
    if llm_response:
        return llm_response, f"llm-{emotion}"

    return generate_supportive_response(message, history or [], emotion), f"nlp-{emotion}"


def crisis_response():
    return (
        "I am really sorry you are feeling this much pain. Please contact a trusted person right now "
        "and reach local emergency services if you might hurt yourself. If you can, move near another person "
        "and send them: 'I need help right now.' You deserve immediate support."
    )


def generate_with_llm(message, history):
    # Prefer Ollama by default so the project becomes a real local LLM chatbot
    # as soon as Ollama is installed and running.
    provider = os.environ.get("CHATBOT_LLM_PROVIDER", "ollama").strip().lower()
    if provider == "ollama":
        return call_ollama(message, history)
    if provider == "openai":
        return call_openai_compatible(message, history)
    return None


def build_messages(message, history):
    messages = [{"role": "system", "content": SYSTEM_PROMPT.strip()}]
    for item in history[-6:]:
        messages.append({"role": "user", "content": item["user_message"]})
        messages.append({"role": "assistant", "content": item["bot_response"]})
    messages.append({"role": "user", "content": message})
    return messages


def call_ollama(message, history):
    payload = {
        "model": os.environ.get("OLLAMA_MODEL", "llama3.2"),
        "messages": build_messages(message, history),
        "stream": False,
    }
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")
    data = post_json(url, payload, headers={})
    if not data:
        return None
    return data.get("message", {}).get("content")


def call_openai_compatible(message, history):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None

    payload = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": build_messages(message, history),
        "temperature": 0.75,
        "max_tokens": 260,
    }
    url = os.environ.get("OPENAI_API_URL", "https://api.openai.com/v1/chat/completions")
    headers = {"Authorization": f"Bearer {api_key}"}
    data = post_json(url, payload, headers=headers)
    if not data:
        return None
    return data.get("choices", [{}])[0].get("message", {}).get("content")


def post_json(url, payload, headers):
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
        return None


def generate_with_nlp(message):
    examples = [item[0] for item in NLP_KNOWLEDGE_BASE]
    answers = [item[1] for item in NLP_KNOWLEDGE_BASE]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(examples + [message])
    scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    best_index = int(scores.argmax())

    if scores[best_index] < 0.08:
        return (
            "I am listening. Tell me a little more about what happened and what you need most right now: "
            "comfort, advice, a calming exercise, or help choosing whether to contact a counsellor."
        )

    return answers[best_index]


def generate_supportive_response(message, history, emotion):
    text = message.strip()
    lower_text = text.lower()

    if is_greeting(lower_text):
        return (
            "Hi, I am here with you. You can talk to me openly, like you would with someone who is listening without judging. "
            "Tell me what happened today, what you are feeling, or what you have been keeping inside."
        )

    if wants_to_talk(lower_text):
        return (
            "Of course. I am listening. You can share everything slowly, one thought at a time. "
            "What is the main thing you want to tell me first?"
        )

    if asks_about_bot(lower_text):
        return (
            "I am here and ready to listen to you. More importantly, how are you feeling right now? "
            "You can tell me honestly, even if it is messy or difficult."
        )

    guidance = generate_with_nlp(message)
    feeling = extract_feeling(lower_text)
    topic = extract_topic(lower_text)
    reflection = build_reflection(text, feeling, topic)
    continuity = build_continuity(history)

    if is_question(lower_text):
        answer_style = (
            "My honest answer: take it gently and do not force yourself to fix everything at once. "
            "Start with the part that is most in your control today."
        )
    elif emotion == "positive":
        answer_style = (
            "I am really glad there is something lighter in your day. Try to notice what helped, "
            "because that can become something you return to later."
        )
    elif emotion == "negative":
        answer_style = (
            "You are not overreacting. When something feels heavy inside, it deserves care, not judgment."
        )
    else:
        answer_style = (
            "Thank you for sharing that with me. I am here to listen, and we can unpack it slowly."
        )

    next_step = choose_next_step(lower_text, emotion)

    return " ".join(part for part in [continuity, reflection, answer_style, guidance, next_step] if part)


def extract_feeling(text):
    for word, feeling in FEELING_WORDS.items():
        if re.search(rf"\b{re.escape(word)}\b", text):
            return feeling
    feeling_match = re.search(r"\bi feel\s+([a-z ]{2,35})", text)
    if feeling_match:
        return feeling_match.group(1).strip()
    return None


def is_greeting(text):
    cleaned = text.strip(" .!?")
    return cleaned in GREETING_WORDS


def wants_to_talk(text):
    talk_phrases = [
        "i want to talk",
        "can i talk",
        "need to talk",
        "talk with you",
        "talk to you",
        "listen to me",
        "can i share",
        "i want to share",
    ]
    return any(phrase in text for phrase in talk_phrases)


def asks_about_bot(text):
    cleaned = text.strip(" .!?")
    return cleaned in {"how are you", "how r u", "how are u", "are you there"}


def extract_topic(text):
    topics = {
        "family": ["family", "parents", "mother", "father", "home"],
        "relationship": ["relationship", "partner", "boyfriend", "girlfriend", "breakup"],
        "friendship": ["friend", "friends", "best friend"],
        "studies": ["study", "exam", "college", "school", "marks", "assignment"],
        "work": ["job", "office", "boss", "work", "career"],
        "sleep": ["sleep", "night", "insomnia"],
        "future": ["future", "career", "life", "goal"],
    }
    for topic, words in topics.items():
        if any(word in text for word in words):
            return topic
    return None


def build_reflection(message, feeling, topic):
    summary = short_summary(message).rstrip(".?!")
    if feeling and topic:
        return f"It sounds like you are feeling {feeling} about {topic}. I hear you: {summary}."
    if feeling:
        return f"It sounds like you are feeling {feeling}. I hear you: {summary}."
    if topic:
        return f"It sounds like {topic} has been on your mind. I hear you: {summary}."
    return f"I hear you. From what you shared, this matters to you: {summary}."


def short_summary(message):
    cleaned = " ".join(message.replace("\n", " ").split())
    if len(cleaned) <= 130:
        return cleaned
    return cleaned[:127].rsplit(" ", 1)[0] + "..."


def build_continuity(history):
    if not history:
        return ""
    last = history[-1]["user_message"].lower()
    if any(word in last for word in ["stress", "anxious", "sad", "sleep", "alone"]):
        return "I remember you were already carrying something heavy in this chat."
    return ""


def is_question(text):
    return "?" in text or text.startswith(("what", "why", "how", "should", "can", "do you", "am i"))


def choose_next_step(text, emotion):
    if "sleep" in text:
        return "For the next 10 minutes, try making your room calmer and let your body know the day is ending."
    if any(word in text for word in ["exam", "study", "assignment"]):
        return "Right now, choose one small study task that can be finished in 15 minutes."
    if any(word in text for word in ["alone", "lonely", "friend"]):
        return "If possible, send one message to a safe person. It can be very simple: 'Can you talk for a few minutes?'"
    if emotion == "negative":
        return "For this moment, take one slow breath and do one kind thing for your body: water, food, a short walk, or sitting somewhere calmer."
    return "You can tell me more, and I will stay with the details instead of rushing you."
