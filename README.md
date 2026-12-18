# SCRAPSENSE — Complete Demonstration Prototype

A locally running Flask + SQLite web prototype for textile offcut inventory, reuse and community marketplace workflows.

## Included
- Registration and login with hashed passwords
- Dashboard
- Profile and multiple saved addresses (add/edit/delete/default)
- Fabric image upload with manually confirmed material and segregation advice
- Scrap inventory with add/delete
- Material-based reuse ideas
- Marketplace listings with mark-as-sold
- Inventory analytics and CSV export
- Rule-based textile help chatbot

## Run on Windows
1. Install Python 3.12 or newer.
2. Extract this folder.
3. Open this folder in VS Code.
4. In Terminal, run:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe app.py
   ```

5. Open this address in Chrome: **http://127.0.0.1:8000**

The app deliberately uses port **8000** rather than 5000 to avoid common Windows port reservation conflicts.

## Demo login
- Email: `demo@scrapsense.local`
- Password: `ScrapSense123!`

You can also create a new account using the registration page.

## Important prototype limitations
- Fabric scanning is a guided demo: users upload an image and confirm the material. It is not a trained image-recognition model.
- The chatbot uses built-in rule-based responses, not a live LLM/API.
- Marketplace listings are local demo records. No real payments, shipping, buyer messaging or external marketplace connection is provided.
- Environmental impact estimates are intentionally not fabricated; verified factors would be needed for carbon/water calculations.

## Data and privacy
The SQLite database (`scrapsense.db`) and uploaded images are stored locally in this project folder. This is a classroom demo, not a production deployment. Before public deployment, configure a strong secret key, HTTPS, CSRF protection, backups, file scanning and production hosting.
