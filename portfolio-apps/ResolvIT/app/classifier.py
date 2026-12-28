"""Small explainable text classifier trained on a disclosed synthetic corpus."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

EXAMPLES = {
    "Access": ["password reset account locked", "cannot login invalid credentials", "permission denied shared folder", "MFA authentication failure", "new employee access provisioning", "VPN account expired"],
    "Hardware": ["laptop battery not charging", "monitor blank screen", "broken keyboard and mouse", "printer paper jam", "computer overheating fan", "damaged hard drive"],
    "Network": ["wifi connection dropping", "internet slow network latency", "DNS resolution failed", "ethernet no connection", "router offline office network", "packet loss connectivity"],
    "Software": ["application crashes on launch", "install software package", "update failed error code", "spreadsheet application freezes", "browser plugin not working", "database client bug"],
}
model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), MultinomialNB(alpha=.25))
model.fit([x for xs in EXAMPLES.values() for x in xs], [k for k,xs in EXAMPLES.items() for x in xs])

def classify(text):
    probabilities = model.predict_proba([text])[0]
    index = int(probabilities.argmax())
    return str(model.classes_[index]), round(float(probabilities[index]), 3)
