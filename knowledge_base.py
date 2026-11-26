"""Knowledge base for the LinguaBot prototype.

Each rule is a short, verified statement of English grammar or vocabulary
(CEFR A1-B1), with a few notes for French-speaking learners.
You can (and should) add your own rules: after editing this file, delete the
'chroma_db' folder so that the index is rebuilt at the next launch.
"""

CATEGORIES = [
    "articles",
    "subject_verb_agreement",
    "verb_tense",
    "prepositions",
    "word_order",
    "plurals_countability",
    "pronouns_possessives",
    "modal_verbs",
    "lexical_choice",
    "false_friends",
    "l1_interference",
    "other",
]

# Categories counted as "vocabulary"; every other category counts as "grammar".
VOCAB_CATEGORIES = {"lexical_choice", "false_friends"}


def _r(id_, level, category, title, text):
    return {"id": id_, "level": level, "category": category, "title": title, "text": text}


RULES = [
    _r("G01", "A1", "articles", "A / an",
       "Use 'a' before a consonant sound and 'an' before a vowel sound: a book, an apple, "
       "an hour (the h is silent), a university (it starts with a 'yoo' sound)."),
    _r("G02", "A1", "articles", "The or no article",
       "Use 'the' for something specific or already mentioned: I bought a book. The book is good. "
       "Do not use 'the' for general ideas or plural things in general: I like music. Dogs are loyal."),
    _r("G03", "A1", "subject_verb_agreement", "Present simple: he / she / it",
       "In the present simple, add -s to the verb after he, she, it: She works. He lives here. "
       "Special forms: have -> has, do -> does, go -> goes. After I, you, we, they, use the base verb: They work."),
    _r("G04", "A1", "l1_interference", "Age and feelings use 'be'",
       "In English, we say age with the verb 'be': I am 20 years old (not 'I have 20 years'). "
       "The same for feelings: I am hungry, I am cold, I am afraid (not 'I have hunger/cold/fear')."),
    _r("G05", "A1", "word_order", "Present simple: negatives and questions",
       "Use do / does + the base verb. Negative: I do not (don't) like tea. She does not (doesn't) like tea "
       "(not 'doesn't likes'). Question: Do you like tea? Does she like tea? "
       "Do not add -s to the main verb after does / doesn't."),
    _r("G06", "A1", "verb_tense", "Present simple or present continuous",
       "Use the present simple for habits and facts: I study every day. "
       "Use the present continuous (am / is / are + verb-ing) for actions happening now: I am studying now."),
    _r("G07", "A1", "verb_tense", "Past simple: regular verbs",
       "For finished actions in the past, add -ed to regular verbs: I visited my friend yesterday. "
       "Spelling: stop -> stopped, study -> studied, live -> lived. Use the same form for all persons."),
    _r("G08", "A2", "verb_tense", "Past simple: common irregular verbs",
       "Irregular verbs have special past forms: go -> went, buy -> bought, see -> saw, eat -> ate, "
       "have -> had, make -> made, take -> took, come -> came, get -> got, write -> wrote. "
       "Example: Yesterday I went to the market and bought some fruit."),
    _r("G09", "A2", "verb_tense", "Past simple: negatives and questions",
       "Use did + the base verb. Negative: I did not (didn't) go. Question: Did you go? "
       "The main verb stays in the base form after did / didn't (not 'did you went')."),
    _r("G10", "A1", "prepositions", "Prepositions of time: at, on, in",
       "Use 'at' for clock times and night: at 5 pm, at night. Use 'on' for days and dates: on Monday, on 5 May. "
       "Use 'in' for months, years, seasons and parts of the day: in July, in 2024, in winter, in the morning."),
    _r("G11", "A1", "prepositions", "Prepositions of place: in, on, at",
       "Use 'in' for inside a space, city or country: in the room, in Chad. "
       "Use 'on' for a surface: on the table. Use 'at' for a point or an address: at the bus stop, at school, at home."),
    _r("G12", "A2", "prepositions", "Movement and arrival: go to, arrive in / at",
       "Use 'to' after go, come, travel: I go to school. I went to the market. "
       "After 'arrive', use 'in' for cities and countries (arrive in N'Djamena) and 'at' for places and buildings "
       "(arrive at the station). Do not use 'at' after 'go'."),
    _r("G13", "A1", "plurals_countability", "Plural nouns",
       "Add -s to make most plurals: book -> books. Add -es after s, x, ch, sh: box -> boxes. "
       "Consonant + y -> -ies: city -> cities. Irregular plurals: man -> men, woman -> women, "
       "child -> children, person -> people."),
    _r("G14", "A1", "plurals_countability", "'People' is plural",
       "'People' is already plural, so use a plural verb: People are friendly. There are many people here. "
       "Do not say 'peoples' for the general meaning, and do not say 'people is'."),
    _r("G15", "A2", "plurals_countability", "Uncountable nouns",
       "Some nouns are uncountable in English: information, advice, furniture, news, homework, luggage, money. "
       "They have no plural -s and no 'a / an': I need some information. Use 'a piece of' to count them: "
       "a piece of advice. (French: 'des informations' -> English: 'some information'.)"),
    _r("G16", "A2", "plurals_countability", "Much, many, a lot of",
       "Use 'many' with countable nouns (many books) and 'much' with uncountable nouns (much water), "
       "mostly in questions and negatives. 'A lot of' works with both: a lot of books, a lot of water."),
    _r("G17", "A1", "plurals_countability", "Some and any",
       "Use 'some' in positive sentences: I have some friends. Use 'any' in negatives and questions: "
       "I don't have any friends. Do you have any friends?"),
    _r("G18", "A2", "word_order", "Comparatives",
       "For short adjectives, add -er + than: taller than, faster than. For long adjectives, use more + adjective + than: "
       "more expensive than. Irregular: good -> better, bad -> worse. Do not use both: not 'more taller', not 'more better'."),
    _r("G19", "A2", "word_order", "Superlatives",
       "Use 'the' + adjective-est for short adjectives (the tallest) and 'the most' + adjective for long ones "
       "(the most interesting). Irregular: the best, the worst. Not 'the most tall'."),
    _r("G20", "A1", "word_order", "There is / there are",
       "Use 'there is' with one thing or uncountable nouns: There is a book. There is some water. "
       "Use 'there are' with plurals: There are two books. There are many people."),
    _r("G21", "A1", "modal_verbs", "Can and can't",
       "'Can' is followed by the base verb without 'to' and never takes -s: She can swim. I can't come. "
       "Question: Can you help me?"),
    _r("G22", "A1", "pronouns_possessives", "Possessive adjectives and 's",
       "Use my, your, his, her, its, our, their before a noun. 'His' or 'her' depends on the owner, not on the thing owned: "
       "Maria loves her brother. John loves his sister. Use 's for a possessor: Maria's book."),
    _r("G23", "A1", "pronouns_possessives", "Subject and object pronouns",
       "Subject pronouns: I, you, he, she, it, we, they. Object pronouns (after a verb or preposition): "
       "me, you, him, her, it, us, them. Example: She helps me. I help her."),
    _r("G24", "A2", "word_order", "Adverbs of frequency",
       "Adverbs like always, usually, often, sometimes, never go before the main verb but after 'be': "
       "She always arrives early. He is never late."),
    _r("G25", "A1", "word_order", "Adjective position",
       "In English the adjective comes before the noun and does not take a plural -s: a red car, two big houses "
       "(not 'a car red', not 'two bigs houses')."),
    _r("G26", "A2", "word_order", "Question word order",
       "Question word + do / does / did (or another auxiliary) + subject + verb: Where do you live? "
       "What did she say? Do not say 'Where you live?'. With 'be': Where is he?"),
    _r("G27", "A2", "verb_tense", "Going to and will",
       "Use 'going to' + base verb for plans and predictions with evidence: I am going to study tonight. "
       "Use 'will' + base verb for quick decisions, promises and predictions: I will help you."),
    _r("G28", "B1", "verb_tense", "Present perfect",
       "Form: have / has + past participle. Use it for experiences, results now, and situations that continue until now: "
       "I have visited Nigeria. She has lost her keys. Do not use it with finished-time words like yesterday or last week; "
       "use the past simple: I visited Nigeria last year."),
    _r("G29", "B1", "l1_interference", "For and since (not 'depuis' + present)",
       "Use 'for' + a length of time and 'since' + a starting point, with the present perfect: "
       "I have lived here for three years. I have lived here since 2020. "
       "Not 'I live here since 2020' (French uses the present with 'depuis', English does not)."),
    _r("G30", "A2", "modal_verbs", "Should, must, have to",
       "'Should' gives advice: You should sleep more. 'Must' and 'have to' express obligation: I have to work tomorrow. "
       "'Don't have to' means not necessary; 'mustn't' means forbidden. Modals take the base verb and no -s."),
    _r("G31", "B1", "verb_tense", "Verb + -ing or to + verb",
       "After enjoy, like, finish, avoid, use the -ing form: I enjoy reading. "
       "After want, need, hope, decide, use to + base verb: I want to learn. Not 'I want to going'."),
    _r("G32", "B1", "verb_tense", "Past continuous",
       "Form: was / were + verb-ing. Use it for an action in progress at a moment in the past, often interrupted "
       "by a past simple action: I was cooking when you called."),
    _r("G33", "B1", "verb_tense", "First conditional",
       "If + present simple, will + base verb: If it rains, we will stay at home. "
       "Do not use 'will' in the if-part: not 'If it will rain'."),
    _r("G34", "B1", "pronouns_possessives", "Relative pronouns: who, which, that",
       "Use 'who' for people, 'which' for things, and 'that' for both: The teacher who helped me is kind. "
       "The book which I bought is good."),
    _r("G35", "A2", "false_friends", "False friends for French speakers",
       "'Actually' means 'in fact', not 'currently' (currently = en ce moment). "
       "'Library' means bibliotheque; a shop that sells books is a 'bookshop' (librairie). "
       "'Sensible' means reasonable; 'sensitive' means sensible in French. "
       "'Eventually' means 'finally', not 'possibly'. 'Attend' a class means assister a un cours."),
    _r("G36", "A2", "lexical_choice", "Make or do",
       "Use 'make' for creating things and some fixed phrases: make a cake, make a mistake, make a decision. "
       "Use 'do' for tasks and activities: do homework, do the dishes, do exercise, do a job."),
    _r("G37", "A2", "lexical_choice", "Say or tell",
       "'Say' is followed by the words or a thing said: He said hello. 'Tell' is followed by a person: "
       "She told me a story. Not 'She said me'."),
    _r("G38", "A2", "l1_interference", "'Agree' is a verb",
       "In English, 'agree' is a verb, so we do not use 'be' before it: I agree with you. "
       "Not 'I am agree' (French: je suis d'accord). Negative: I don't agree."),
]
