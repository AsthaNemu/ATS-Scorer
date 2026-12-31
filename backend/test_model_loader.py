from backend.models.model_loader import load_all_models

print("Loading NLP models...\n")

models = load_all_models()

print("\n========== MODEL LOADER TEST ==========")

print("spaCy model:", models["nlp"].meta["name"])

print(
    "SentenceTransformer:",
    models["embedder"].get_sentence_embedding_dimension()
)

print("\nMODEL LOADING SUCCESSFUL!")