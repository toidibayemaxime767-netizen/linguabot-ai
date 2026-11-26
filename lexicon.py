"""Verified French -> English lexicon (CEFR A1-B1) for the LinguaBot prototype.

Each entry: French word/phrase, main English translation, alternatives, part of speech,
level, a simple example (EN + FR) and an optional tip for French speakers.
Add your own entries: after editing this file, delete the 'chroma_db' folder so that the
search index is rebuilt at the next launch.
"""
import re
import unicodedata


def _w(fr, en, pos, level, ex_en, ex_fr, alt=(), note=None):
    return {"fr": fr, "en": en, "alt": list(alt), "pos": pos, "level": level,
            "ex_en": ex_en, "ex_fr": ex_fr, "note": note}


_BE = "In English we use 'be' (I am ...), not 'have'."

LEXICON = [
    # ---- Greetings and useful phrases
    _w("bonjour", "hello", "interjection", "A1", "Hello! How are you?", "Bonjour ! Comment allez-vous ?",
       ["good morning"], "Use 'good morning' before noon; 'hello' works at any time."),
    _w("bonsoir", "good evening", "interjection", "A1", "Good evening, Mr Ali.", "Bonsoir, Monsieur Ali."),
    _w("bonne nuit", "good night", "phrase", "A1", "Good night, Mum.", "Bonne nuit, maman.", [],
       "'Good night' is said when someone goes to bed or leaves at night, not as a greeting."),
    _w("au revoir", "goodbye", "interjection", "A1", "Goodbye, see you tomorrow.", "Au revoir, à demain.", ["bye"]),
    _w("à bientôt", "see you soon", "phrase", "A1", "See you soon!", "À bientôt !"),
    _w("merci", "thank you", "interjection", "A1", "Thank you for your help.", "Merci pour votre aide.", ["thanks"]),
    _w("de rien", "you're welcome", "phrase", "A1", "Thank you! - You're welcome.", "Merci ! - De rien.", ["no problem"]),
    _w("s'il vous plaît", "please", "adverb", "A1", "Can I have some water, please?",
       "Puis-je avoir de l'eau, s'il vous plaît ?"),
    _w("excusez-moi", "excuse me", "phrase", "A1", "Excuse me, where is the school?", "Excusez-moi, où est l'école ?"),
    _w("désolé", "sorry", "adjective", "A1", "I am sorry I am late.", "Je suis désolé d'être en retard.", [],
       "Say 'I am sorry' with the verb 'be'."),
    _w("bienvenue", "welcome", "interjection", "A1", "Welcome to our school.", "Bienvenue dans notre école."),
    _w("enchanté", "nice to meet you", "phrase", "A1", "Nice to meet you.", "Enchanté.", ["pleased to meet you"]),
    _w("comment allez-vous ?", "how are you?", "phrase", "A1", "How are you today?",
       "Comment allez-vous aujourd'hui ?", ["how are you doing?"]),
    _w("je m'appelle", "my name is", "phrase", "A1", "My name is Moudengar.", "Je m'appelle Moudengar.", [],
       "Say 'My name is ...' (not 'I call myself')."),
    _w("je ne comprends pas", "I don't understand", "phrase", "A1", "Sorry, I don't understand.",
       "Désolé, je ne comprends pas."),
    _w("combien ça coûte ?", "how much is it?", "phrase", "A1", "How much is this book?",
       "Combien coûte ce livre ?", ["how much does it cost?"]),
    _w("j'ai faim", "I am hungry", "phrase", "A1", "I am hungry. Let's eat!", "J'ai faim. Mangeons !", [], _BE),
    _w("j'ai soif", "I am thirsty", "phrase", "A1", "I am thirsty. I need some water.",
       "J'ai soif. J'ai besoin d'eau.", [], _BE),
    _w("j'ai froid", "I am cold", "phrase", "A1", "I am cold. Close the window, please.",
       "J'ai froid. Fermez la fenêtre, s'il vous plaît.", [], _BE),
    _w("j'ai chaud", "I am hot", "phrase", "A1", "I am hot. Open the window.",
       "J'ai chaud. Ouvrez la fenêtre.", [], _BE),
    _w("j'ai peur", "I am afraid", "phrase", "A2", "I am afraid of dogs.", "J'ai peur des chiens.",
       ["I am scared"], _BE),
    # ---- Family and people
    _w("famille", "family", "noun", "A1", "I love my family.", "J'aime ma famille."),
    _w("mère", "mother", "noun", "A1", "My mother is a teacher.", "Ma mère est enseignante.", ["mum", "mom"]),
    _w("père", "father", "noun", "A1", "My father works in a bank.", "Mon père travaille dans une banque.", ["dad"]),
    _w("frère", "brother", "noun", "A1", "I have two brothers.", "J'ai deux frères."),
    _w("sœur", "sister", "noun", "A1", "My sister is ten years old.", "Ma sœur a dix ans."),
    _w("enfant", "child", "noun", "A1", "The child is playing.", "L'enfant joue.", [],
       "The plural is irregular: 'children'."),
    _w("ami", "friend", "noun", "A1", "He is my friend.", "C'est mon ami."),
    _w("mari", "husband", "noun", "A1", "Her husband is a doctor.", "Son mari est médecin."),
    _w("femme", "woman", "noun", "A1", "That woman is my teacher.", "Cette femme est ma professeure.", ["wife"],
       "'Femme' can also mean 'wife': my wife."),
    # ---- Places
    _w("maison", "house", "noun", "A1", "This is my house.", "C'est ma maison.", ["home"],
       "'House' is the building; 'home' is the place where you live."),
    _w("école", "school", "noun", "A1", "I go to school by bike.", "Je vais à l'école à vélo."),
    _w("ville", "city", "noun", "A1", "N'Djamena is a big city.", "N'Djaména est une grande ville.", ["town"]),
    _w("village", "village", "noun", "A1", "My grandmother lives in a small village.",
       "Ma grand-mère habite dans un petit village."),
    _w("marché", "market", "noun", "A1", "I buy fruit at the market.", "J'achète des fruits au marché."),
    _w("hôpital", "hospital", "noun", "A1", "The hospital is near the station.", "L'hôpital est près de la gare."),
    _w("bibliothèque", "library", "noun", "A1", "I read books in the library.",
       "Je lis des livres à la bibliothèque.", [], "False friend: a 'library' is a 'bibliothèque'. A shop is a 'bookshop'."),
    _w("librairie", "bookshop", "noun", "A2", "I bought a book at the bookshop.",
       "J'ai acheté un livre à la librairie.", ["bookstore"], "False friend: 'library' means 'bibliothèque'."),
    _w("rue", "street", "noun", "A1", "The street is very long.", "La rue est très longue."),
    _w("chambre", "bedroom", "noun", "A1", "My bedroom is small.", "Ma chambre est petite.", ["room"]),
    _w("cuisine", "kitchen", "noun", "A1", "My mother is in the kitchen.", "Ma mère est dans la cuisine.", ["cooking"]),
    _w("pays", "country", "noun", "A1", "Chad is a country in Africa.", "Le Tchad est un pays d'Afrique."),
    _w("église", "church", "noun", "A1", "The church is on the main road.", "L'église est sur la route principale."),
    _w("mosquée", "mosque", "noun", "A1", "The mosque is very old.", "La mosquée est très ancienne."),
    _w("gare", "station", "noun", "A2", "The bus station is far from here.", "La gare routière est loin d'ici."),
    _w("magasin", "shop", "noun", "A1", "The shop opens at eight.", "Le magasin ouvre à huit heures.", ["store"]),
    # ---- Food and drink
    _w("pain", "bread", "noun", "A1", "I eat bread for breakfast.", "Je mange du pain au petit déjeuner.", [],
       "'Bread' is uncountable: some bread, a piece of bread."),
    _w("eau", "water", "noun", "A1", "Can I have some water?", "Puis-je avoir de l'eau ?"),
    _w("riz", "rice", "noun", "A1", "We eat rice every day.", "Nous mangeons du riz tous les jours."),
    _w("viande", "meat", "noun", "A1", "I do not eat meat.", "Je ne mange pas de viande."),
    _w("poisson", "fish", "noun", "A1", "The fish is fresh.", "Le poisson est frais."),
    _w("fruit", "fruit", "noun", "A1", "I eat fruit every morning.", "Je mange des fruits chaque matin.", [],
       "'Fruit' is usually uncountable: some fruit."),
    _w("légume", "vegetable", "noun", "A1", "She cooks vegetables.", "Elle cuisine des légumes."),
    _w("lait", "milk", "noun", "A1", "I drink milk in the morning.", "Je bois du lait le matin."),
    _w("thé", "tea", "noun", "A1", "Would you like some tea?", "Voulez-vous du thé ?"),
    _w("café", "coffee", "noun", "A1", "I drink coffee at work.", "Je bois du café au travail."),
    _w("œuf", "egg", "noun", "A1", "I eat an egg for breakfast.", "Je mange un œuf au petit déjeuner."),
    _w("sucre", "sugar", "noun", "A1", "Do you want sugar in your tea?", "Voulez-vous du sucre dans votre thé ?"),
    _w("sel", "salt", "noun", "A1", "Please pass the salt.", "Passez-moi le sel, s'il vous plaît."),
    # ---- School
    _w("livre", "book", "noun", "A1", "This book is interesting.", "Ce livre est intéressant."),
    _w("stylo", "pen", "noun", "A1", "I need a pen.", "J'ai besoin d'un stylo."),
    _w("cahier", "notebook", "noun", "A1", "Open your notebook.", "Ouvrez votre cahier.", ["exercise book"]),
    _w("professeur", "teacher", "noun", "A1", "Our teacher is very kind.", "Notre professeur est très gentil.", [],
       "'Professor' is a teacher at a university."),
    _w("étudiant", "student", "noun", "A1", "He is a student at the university.",
       "Il est étudiant à l'université."),
    _w("classe", "class", "noun", "A1", "There are forty students in my class.",
       "Il y a quarante élèves dans ma classe.", ["classroom"]),
    _w("devoirs", "homework", "noun", "A2", "I do my homework after school.",
       "Je fais mes devoirs après l'école.", [], "'Homework' is uncountable: no plural, no 'a'."),
    _w("examen", "exam", "noun", "A2", "The exam is on Monday.", "L'examen a lieu lundi.", ["test"]),
    _w("mot", "word", "noun", "A1", "I do not know this word.", "Je ne connais pas ce mot."),
    _w("phrase", "sentence", "noun", "A2", "Write a short sentence.", "Écrivez une phrase courte.", [],
       "False friend: in English 'phrase' means a small group of words, not a full sentence."),
    # ---- Time
    _w("aujourd'hui", "today", "adverb", "A1", "Today is Monday.", "Aujourd'hui, c'est lundi."),
    _w("demain", "tomorrow", "adverb", "A1", "I will call you tomorrow.", "Je vous appellerai demain."),
    _w("hier", "yesterday", "adverb", "A1", "Yesterday I went to the market.", "Hier, je suis allé au marché."),
    _w("semaine", "week", "noun", "A1", "I study English three times a week.",
       "J'étudie l'anglais trois fois par semaine."),
    _w("mois", "month", "noun", "A1", "There are twelve months in a year.", "Il y a douze mois dans une année."),
    _w("année", "year", "noun", "A1", "This year I am learning English.", "Cette année, j'apprends l'anglais."),
    _w("heure", "hour", "noun", "A1", "The lesson lasts one hour.", "Le cours dure une heure.", ["o'clock"],
       "'Il est trois heures' = 'It is three o'clock'."),
    _w("matin", "morning", "noun", "A1", "I study in the morning.", "J'étudie le matin."),
    _w("soir", "evening", "noun", "A1", "We eat together in the evening.", "Nous mangeons ensemble le soir."),
    _w("nuit", "night", "noun", "A1", "It is dark at night.", "Il fait noir la nuit."),
    _w("jour", "day", "noun", "A1", "I work every day.", "Je travaille tous les jours."),
    # ---- Colors
    _w("rouge", "red", "adjective", "A1", "She has a red bag.", "Elle a un sac rouge.", [],
       "Adjectives do not change in English: red bags (not 'reds')."),
    _w("bleu", "blue", "adjective", "A1", "The sky is blue.", "Le ciel est bleu."),
    _w("vert", "green", "adjective", "A1", "The trees are green.", "Les arbres sont verts."),
    _w("noir", "black", "adjective", "A1", "He wears a black shirt.", "Il porte une chemise noire."),
    _w("blanc", "white", "adjective", "A1", "The wall is white.", "Le mur est blanc."),
    # ---- Adjectives
    _w("grand", "big", "adjective", "A1", "They have a big house.", "Ils ont une grande maison.",
       ["large", "tall"], "For a person's height, use 'tall'."),
    _w("petit", "small", "adjective", "A1", "I have a small phone.", "J'ai un petit téléphone.", ["little", "short"]),
    _w("bon", "good", "adjective", "A1", "This food is good.", "Cette nourriture est bonne."),
    _w("mauvais", "bad", "adjective", "A1", "The weather is bad today.", "Il fait mauvais aujourd'hui."),
    _w("beau", "beautiful", "adjective", "A1", "It is a beautiful day.", "C'est une belle journée.",
       ["handsome", "nice"]),
    _w("content", "happy", "adjective", "A1", "I am happy today.", "Je suis content aujourd'hui.", ["glad"]),
    _w("chaud", "hot", "adjective", "A1", "The tea is hot.", "Le thé est chaud.", ["warm"]),
    _w("froid", "cold", "adjective", "A1", "The water is cold.", "L'eau est froide."),
    _w("nouveau", "new", "adjective", "A1", "I have a new teacher.", "J'ai un nouveau professeur."),
    _w("vieux", "old", "adjective", "A1", "My grandfather is old.", "Mon grand-père est vieux."),
    _w("difficile", "difficult", "adjective", "A1", "English is not difficult.", "L'anglais n'est pas difficile.",
       ["hard"]),
    _w("facile", "easy", "adjective", "A1", "This exercise is easy.", "Cet exercice est facile."),
    _w("fatigué", "tired", "adjective", "A1", "I am tired.", "Je suis fatigué."),
    _w("malade", "sick", "adjective", "A1", "My brother is sick.", "Mon frère est malade.", ["ill"]),
    _w("sympathique", "nice", "adjective", "A2", "Your neighbour is very nice.", "Votre voisin est très sympathique.",
       ["friendly"], "False friend: 'sympathetic' means 'compatissant' (showing pity)."),
    _w("raisonnable", "sensible", "adjective", "B1", "That is a sensible idea.", "C'est une idée raisonnable.",
       ["reasonable"]),
    _w("sensible", "sensitive", "adjective", "B1", "She is very sensitive.", "Elle est très sensible.", [],
       "False friend: English 'sensible' means 'raisonnable'."),
    # ---- Verbs
    _w("manger", "to eat", "verb", "A1", "We eat at noon.", "Nous mangeons à midi."),
    _w("boire", "to drink", "verb", "A1", "I drink water every day.", "Je bois de l'eau tous les jours."),
    _w("aller", "to go", "verb", "A1", "I go to school every day.", "Je vais à l'école tous les jours."),
    _w("venir", "to come", "verb", "A1", "Can you come tomorrow?", "Pouvez-vous venir demain ?"),
    _w("avoir", "to have", "verb", "A1", "I have two sisters.", "J'ai deux sœurs."),
    _w("être", "to be", "verb", "A1", "I am a student.", "Je suis étudiant."),
    _w("faire", "to do", "verb", "A1", "I do my homework.", "Je fais mes devoirs.", ["to make"],
       "'Do' is for tasks (do homework); 'make' is for creating (make a cake)."),
    _w("parler", "to speak", "verb", "A1", "I speak French and English.", "Je parle français et anglais.", ["to talk"]),
    _w("apprendre", "to learn", "verb", "A1", "I learn English every day.", "J'apprends l'anglais tous les jours."),
    _w("comprendre", "to understand", "verb", "A1", "Do you understand?", "Comprenez-vous ?"),
    _w("aimer", "to like", "verb", "A1", "I like music.", "J'aime la musique.", ["to love"],
       "'Like' is milder than 'love'. Say 'I love my mother', 'I like tea'."),
    _w("vouloir", "to want", "verb", "A1", "I want some water.", "Je veux de l'eau."),
    _w("pouvoir", "can", "verb", "A1", "I can swim.", "Je peux nager.", ["to be able to"],
       "'Can' is followed by the base verb, without 'to'."),
    _w("savoir", "to know", "verb", "A1", "I know the answer.", "Je connais la réponse.", ["to know how to"]),
    _w("voir", "to see", "verb", "A1", "I can see the school.", "Je vois l'école."),
    _w("travailler", "to work", "verb", "A1", "She works in a hospital.", "Elle travaille dans un hôpital."),
    _w("habiter", "to live", "verb", "A1", "I live in N'Djamena.", "J'habite à N'Djaména."),
    _w("acheter", "to buy", "verb", "A1", "I buy bread every morning.", "J'achète du pain chaque matin."),
    _w("écrire", "to write", "verb", "A1", "I write a letter.", "J'écris une lettre."),
    _w("lire", "to read", "verb", "A1", "I read a book every week.", "Je lis un livre chaque semaine."),
    _w("dormir", "to sleep", "verb", "A1", "The baby is sleeping.", "Le bébé dort."),
    _w("ouvrir", "to open", "verb", "A1", "Please open the door.", "Ouvrez la porte, s'il vous plaît."),
    _w("fermer", "to close", "verb", "A1", "Close the window, please.", "Fermez la fenêtre, s'il vous plaît.",
       ["to shut"]),
    _w("donner", "to give", "verb", "A1", "Give me the book, please.", "Donnez-moi le livre, s'il vous plaît."),
    _w("prendre", "to take", "verb", "A1", "I take the bus to school.", "Je prends le bus pour aller à l'école."),
    _w("rester", "to stay", "verb", "A2", "I stay at home on Sunday.", "Je reste à la maison le dimanche."),
    _w("regarder", "to look at", "verb", "A2", "Look at the board.", "Regardez le tableau.", ["to watch"],
       "Say 'look AT' something; 'watch' is for TV or a match."),
    _w("écouter", "to listen to", "verb", "A2", "I listen to music every day.", "J'écoute de la musique tous les jours.",
       ["to listen"], "Say 'listen TO' something; French has no preposition here."),
    _w("chercher", "to look for", "verb", "A2", "I am looking for my keys.", "Je cherche mes clés.",
       ["to search for"], "Say 'look FOR' something."),
    _w("attendre", "to wait", "verb", "A2", "Please wait here.", "Attendez ici, s'il vous plaît.", ["to wait for"],
       "False friend: 'to attend' means 'assister à'. Say 'wait FOR someone'."),
    _w("demander", "to ask", "verb", "A2", "I ask the teacher a question.", "Je pose une question au professeur.",
       [], "False friend: 'to demand' is much stronger than 'demander'."),
    _w("visiter", "to visit", "verb", "A2", "We visit my aunt on Sundays.", "Nous rendons visite à ma tante le dimanche."),
    _w("finir", "to finish", "verb", "A2", "I finish work at five.", "Je finis le travail à cinq heures."),
    _w("commencer", "to start", "verb", "A2", "The lesson starts at eight.", "Le cours commence à huit heures.",
       ["to begin"]),
    _w("marcher", "to walk", "verb", "A2", "I walk to school.", "Je vais à l'école à pied.", [],
       "For a machine that works, use 'to work': the phone works."),
    # ---- Common false friends and B1 vocabulary
    _w("actuellement", "currently", "adverb", "B1", "I am currently studying English.",
       "J'étudie actuellement l'anglais.", ["at the moment"], "False friend: 'actually' means 'en fait'."),
    _w("en fait", "actually", "adverb", "B1", "Actually, I do not like coffee.", "En fait, je n'aime pas le café.",
       ["in fact"]),
    _w("assister à", "to attend", "verb", "B1", "I attend English classes.", "J'assiste à des cours d'anglais.", [],
       "False friend: 'to assist' means 'aider' (to help)."),
    _w("éventuellement", "possibly", "adverb", "B1", "We could possibly meet on Friday.",
       "Nous pourrions éventuellement nous voir vendredi.", ["perhaps"],
       "False friend: 'eventually' means 'finalement' (in the end)."),
    _w("finalement", "finally", "adverb", "B1", "Finally, we arrived at the hotel.",
       "Finalement, nous sommes arrivés à l'hôtel.", ["in the end", "eventually"]),
    _w("argent", "money", "noun", "A2", "I do not have much money.", "Je n'ai pas beaucoup d'argent.", ["silver"],
       "'Money' is uncountable: no plural."),
    _w("travail", "work", "noun", "A2", "My work is interesting.", "Mon travail est intéressant.", [],
       "'Work' is uncountable. A particular job is 'un emploi' = a job."),
    _w("emploi", "job", "noun", "A2", "She is looking for a job.", "Elle cherche un emploi."),
    _w("voiture", "car", "noun", "A1", "My father has a new car.", "Mon père a une nouvelle voiture."),
    _w("téléphone", "phone", "noun", "A1", "My phone is on the table.", "Mon téléphone est sur la table.",
       ["telephone"]),
    _w("ordinateur", "computer", "noun", "A1", "I use a computer at school.", "J'utilise un ordinateur à l'école."),
    _w("santé", "health", "noun", "A2", "Health is very important.", "La santé est très importante."),
    _w("médecin", "doctor", "noun", "A1", "I need to see a doctor.", "Je dois voir un médecin."),
    _w("location", "rental", "noun", "B1", "The car rental is expensive.", "La location de la voiture est chère.",
       ["hire"], "False friend: English 'location' means 'lieu' (a place)."),
    _w("lecture", "reading", "noun", "B1", "Reading is good for your English.",
       "La lecture est bonne pour votre anglais.", [],
       "False friend: English 'lecture' means 'cours magistral' (a talk given by a teacher)."),
]

for _i, _e in enumerate(LEXICON):
    _e["id"] = f"L{_i:03d}"


# ---------------------------------------------------------------- Lookup helpers
def normalize(text):
    """Lowercase, remove accents and punctuation, unify apostrophes."""
    t = text.strip().lower().replace("\u2019", "'").replace("œ", "oe")
    t = unicodedata.normalize("NFD", t)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[?!.,;:\"]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


_ARTICLE = re.compile(r"^(le|la|les|l'|un|une|des|du|de la|de l'|d')\s*")
_INDEX = {normalize(e["fr"]): e for e in LEXICON}


def lookup(text):
    """Exact lookup (ignoring accents, case and a leading article). Returns an entry or None."""
    key = normalize(text)
    if key in _INDEX:
        return _INDEX[key]
    stripped = _ARTICLE.sub("", key).strip()
    return _INDEX.get(stripped)
