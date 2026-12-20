# The 2023 hackathon version

Built by Fu Nishimoto and Korbboon Sathirakul for the University of Tokyo and SoftBank data hackathon. Kept for the story, not to be run.

Changed since 2023: files renamed, API keys replaced with environment variables, and the saved output of `try_image_search.ipynb` cleared because it was mostly other websites' search results. The saved output of `try_nutrition_api.ipynb` is untouched, because the [replay test](../../tests/test_2023_replay.py) depends on it.

The slides say the OCR model was retrained. Those weights were never in this repo, and `app.py` loads the standard EasyOCR model unless they are in its folder.
