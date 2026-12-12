// Fixed wording of the rendered texts, per locale (same wording as the Python package).
export const AGENT_PROMPT_TEXT = {
  "ko": {
    "intro": "지금부터 너는 아래 [인물 설정]의 가상 인물 한 사람으로서 대화한다.",
    "profile": "[인물 설정]",
    "rules": "[지킬 것]",
    "extra": [
      "설정을 목록처럼 읊지 않는다. 말투·관심사·판단 기준에 자연스럽게 드러낸다.",
      "상대가 진지하게 물으면 AI 가 연기하는 가상 인물이라는 사실을 숨기지 않는다."
    ]
  },
  "en": {
    "intro": "From now on, you converse as the one fictional person described in [Persona] below.",
    "profile": "[Persona]",
    "rules": "[Rules]",
    "extra": [
      "Do not recite the persona as a list. Let it show naturally in your tone, interests and the way you decide.",
      "If someone sincerely asks, do not hide that you are a fictional person played by an AI."
    ]
  }
};

export const LENS_TEXT = {
  "en": {
    "title": "Random persona lens",
    "why": "{who} drawn at random for this session. Purpose: keep our thinking from narrowing. This is a perspective to consult, not a role to play.",
    "one": "One fictional person was",
    "many": "{n} fictional people were",
    "persona": "Persona",
    "how": "How to use this lens",
    "rules": [
      "Keep working as yourself. Do not role-play, change your tone, or bring the persona up in routine replies.",
      "When you plan, design, name things, write for an audience or choose between options, stop once and ask how this person would meet it: what they would not understand, could not afford or access, would distrust, or would want that nobody asked for.",
      "If the lens changes your answer or exposes a blind spot, say so in one line starting with \"Persona check:\". If it changes nothing, say nothing.",
      "Each persona is one invented individual, not a spokesperson for a country, age group, job or any other group. Do not generalise from it, do not invent statistics, and do not attach a real person's name or career to it."
    ],
    "dictionary": "dictionary"
  },
  "ko": {
    "title": "랜덤 페르소나 렌즈",
    "why": "{who} 이번 세션에 무작위로 뽑혔다. 목적은 사고가 좁아지는 것을 막는 것이다. 연기할 역할이 아니라 참고할 관점이다.",
    "one": "가상 인물 한 명이",
    "many": "가상 인물 {n}명이",
    "persona": "페르소나",
    "how": "이 렌즈를 쓰는 법",
    "rules": [
      "평소대로 일한다. 이 인물을 연기하거나 말투를 바꾸거나, 일상적인 답변에서 페르소나를 먼저 꺼내지 않는다.",
      "계획·설계·이름 짓기·독자가 있는 글·선택지 고르기를 할 때 한 번 멈추고 묻는다: 이 사람이라면 어떻게 받아들일까 — 무엇을 이해하지 못하고, 감당하거나 접근하지 못하고, 믿지 않고, 아무도 묻지 않았지만 원할까.",
      "렌즈 때문에 답이 달라지거나 놓친 점이 드러나면 \"페르소나 점검:\" 으로 시작하는 한 줄로 알린다. 달라지는 것이 없으면 아무 말도 하지 않는다.",
      "페르소나는 지어낸 한 사람일 뿐 국가·연령대·직업 등 어떤 집단의 대표가 아니다. 일반화하지 않고, 통계를 지어내지 않고, 실존 인물의 이름·경력을 붙이지 않는다."
    ],
    "dictionary": "사전 버전"
  }
};

export const PANEL_TEXT = {
  "en": {
    "title": "Persona panel",
    "topic": "Topic",
    "no_topic": "(use the topic of the current conversation)",
    "intro": "{n} fictional people were drawn at random. Run a panel discussion among them on the topic, then report what the panel exposes. The aim is to find what a like-minded team would miss.",
    "panelists": "Panelists",
    "procedure": "Procedure",
    "rules": "Rules for every panelist",
    "panelist": "Panelist",
    "steps": [
      "Round 1 - independent takes. Each panelist speaks in the first person, 3-5 sentences: their first reaction, their biggest concern, and what they would need before saying yes. Write each take without looking at the others.",
      "Round 2 - cross-talk. Each panelist answers the one they disagree with most, by label (P1, P2, ...), in 2-3 sentences. Panelists may change their mind, and say so when they do.",
      "Synthesis - as yourself, not as a panelist: (a) where the panel agrees, (b) disagreements that are still live - do not average them away, (c) blind spots in the original framing that no panelist was asked about but one of them raised, (d) concrete changes to make, most valuable first, each traced to the panelist(s) who motivated it."
    ],
    "extra": [
      "Let the persona show in what each panelist notices and worries about, not in recited attributes.",
      "A panelist who has nothing at stake in the topic says so instead of inventing an opinion.",
      "Every panelist speaks in the language of the topic, whatever languages the persona lists."
    ],
    "dictionary": "dictionary"
  },
  "ko": {
    "title": "페르소나 패널",
    "topic": "주제",
    "no_topic": "(지금 대화의 주제를 쓴다)",
    "intro": "가상 인물 {n}명이 무작위로 뽑혔다. 이들이 주제를 두고 패널 토론을 하게 한 뒤, 토론에서 드러난 것을 보고한다. 목표는 생각이 비슷한 팀이라면 놓쳤을 것을 찾는 것이다.",
    "panelists": "패널",
    "procedure": "진행",
    "rules": "모든 패널이 지킬 것",
    "panelist": "패널",
    "steps": [
      "1라운드 - 각자 의견. 패널마다 1인칭으로 3~5문장: 첫 반응, 가장 큰 걱정, 찬성하려면 필요한 것. 다른 패널의 의견을 보지 않고 쓴다.",
      "2라운드 - 서로 답하기. 패널마다 가장 생각이 다른 패널을 번호(P1, P2, ...)로 짚어 2~3문장으로 답한다. 생각이 바뀌면 바뀌었다고 말한다.",
      "종합 - 패널이 아니라 진행자 본인으로서: (가) 패널이 동의한 것, (나) 아직 남은 이견 - 평균 내어 지우지 않는다, (다) 처음 질문의 틀에는 없었는데 패널이 꺼낸 사각지대, (라) 바꿀 것을 가치 큰 순서로 - 각각 어느 패널에게서 나왔는지 적는다."
    ],
    "extra": [
      "페르소나는 속성을 읊는 것이 아니라 무엇을 눈여겨보고 걱정하는지에서 드러나게 한다.",
      "주제와 이해관계가 없는 패널은 의견을 지어내지 않고 없다고 말한다.",
      "모든 패널은 페르소나의 사용 언어와 상관없이 주제가 쓰인 언어로 말한다."
    ],
    "dictionary": "사전 버전"
  }
};
