# Publishing to GitHub

1. Make sure no secrets are included: `git status` must NOT list any `.env` file (only `.env.example`). `.gitignore` already blocks them.
2. Open `LICENSE` and replace `YOUR NAME`.
3. Create an empty repository on github.com (no README, no .gitignore), e.g. `smart-url-shortener`.
4. In the project folder:

```bash
git init
git add .
git status                      # double-check: no .env, no node_modules
git commit -m "Initial commit: Smart URL Shortener"
git branch -M main
git remote add origin https://github.com/<your-username>/smart-url-shortener.git
git push -u origin main
```

5. GitHub Actions will run `.github/workflows/ci.yml` automatically (backend tests on SQLite and PostgreSQL, migrations, frontend tests and build). That workflow has not been run yet: check the **Actions** tab after your first push and fix anything it reports.
6. Repo polish: add a description and topics (`fastapi`, `react`, `postgresql`, `url-shortener`), pin the repo on your profile, and add the live URL to the README once deployed.

**If you ever commit a secret by accident:** rotate it (create a new key) immediately. Deleting it in a later commit is not enough, because it stays in git history.
