# Git & deploy commands (run inside the project folder)
git init
git branch -M main
git add .
git commit -m "feat: launch interactive Egypt retail BI app"
git remote add origin https://github.com/<your-username>/bidm-bi-app.git
git push -u origin main
# Then: share.streamlit.io -> Create app -> repo, branch main, file app.py -> Deploy
# Finally paste the live URL + a screenshot into README.md and commit:
git add . && git commit -m "docs: add live URL and screenshot" && git push
