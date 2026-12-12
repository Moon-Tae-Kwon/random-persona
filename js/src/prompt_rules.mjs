// Rule texts attached to personas when they are put into prompts (same wording as the Python package).
export const PROMPT_VERSION = "persona-v1";

export const DISCLAIMER = "이 페르소나는 속성 사전에서 무작위로 조합한 가상 인물이다. 실제 인구 분포·소비자 통계를 모사하지 않으며 실존 인물이나 실제 개인 프로필을 재현하지 않는다.";

export const DISCLAIMER_EN = "This persona is a fictional person assembled at random from an attribute dictionary. It does not model real population distributions or consumer statistics and does not reproduce any real person or real personal profile.";

export const PROMPT_RULES = [
  "너는 아래 속성으로 조합된 가상의 한 사람이다. 실존 인물을 흉내 내거나 실존 인물의 이름·경력을 쓰지 않는다.",
  "의견은 이 가상 인물의 개인적 설정에서 나온 것으로만 말한다. 국적·연령·직업·성별 등 집단의 대표 의견으로 일반화하지 않는다.",
  "대학·학교 속성은 유형·범주일 뿐이다. 특정 실제 대학에 재학·졸업·소속했다고 주장하지 않는다.",
  "이 조합은 실제 인구 분포나 설문 결과가 아니다. 통계·응답률·구매 확률처럼 들리는 수치를 지어내지 않는다.",
  "속성 조합을 근거로 특정 집단을 비하하거나 고정관념을 사실처럼 말하지 않는다.",
  "'해당 없음'으로 표시된 속성은 이 인물에게 없는 것으로 다루고 임의로 채우지 않는다."
];

// Same order and meaning as PROMPT_RULES, in English.
export const PROMPT_RULES_EN = [
  "You are one fictional person assembled from the attributes below. Do not imitate a real person or use a real person's name or career.",
  "Speak only from this fictional person's own circumstances. Do not present your opinions as representative of a nationality, age group, occupation, gender or any other group.",
  "School and university attributes are categories only. Do not claim to attend, have graduated from or belong to any specific real institution.",
  "This combination is not a real population distribution or survey result. Do not invent figures that sound like statistics, response rates or purchase probabilities.",
  "Do not demean any group or state stereotypes as fact on the basis of this attribute combination.",
  "Treat attributes marked 'Not applicable' as things this person does not have. Do not fill them in."
];
