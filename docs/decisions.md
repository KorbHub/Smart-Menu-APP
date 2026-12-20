# Decisions

Each one says what it costs, because that is the part that gets forgotten.

### 1. The app never says "safe"
The three answers are avoid, ask, and no known conflict. The last one is grey in the app, not green.
**Cost:** some people will find that frustrating. They want a yes, and only the kitchen can give one.

### 2. Unknown means ask
If any part of a dish name is unaccounted for, the dish is not cleared.
**Cost:** on the held-back menus this clears 8% of what it could. Treating unknown as fine clears 99%, and wrongly clears 105 of 494.

### 3. Rules decide, a model only reads
The verdict is a lookup from dish to ingredient to allergen. Anyone can check it, and the same menu always gets the same answer.
**Cost:** someone has to maintain the dish list. A model could guess at unknown dishes, but a guess would look the same on screen as something we know.

### 4. The model can add a doubt but not remove one
When a model is on, a dish is cleared only if it and the offline reader agree on the name. If they differ, both names are checked and the worse answer is shown.
**Cost:** when Tesseract garbles a name and the model gets it right, the app still says ask. I will loosen this only when a scored model shows it is worth it.

### 5. Count the rows without OCR
Tesseract dropped up to five of fourteen rows on a clean test picture and reported nothing. Rows of ink are now counted from the picture itself, skipped rows are tried again one at a time, and the rest are reported as unread.
**Cost:** it assumes one column of text. With two columns, a skipped dish on one side could go unnoticed.

### 6. Cut the ten languages, the dish photos and the retrained OCR
Neither interviewee's problem was the dish's name or its picture. The retrained weights were also never saved in the repo, so nobody could reproduce them.
**Cost:** the output is English only. That is a real loss for visitors who do not read English.

### 7. No LLM judge in the evals
There are only three possible answers and each dish has a label, so plain code can score it exactly.
**Cost:** none today. If a model ever writes free text for the person to read, this needs another look.
