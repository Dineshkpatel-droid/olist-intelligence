# Publish Olist Intelligence on GitHub

These files complement the local project. They do not change the application or database. Keep your existing .env private.

## 1. Prepare the repository

Extract the documentation ZIP into the project root. If you already have a README or requirements.txt, inspect any differences before replacing it. The requirements file lists core dependencies without pins; it is not an exact environment lock.

Append the ignore rules to your existing .gitignore:

```powershell
Add-Content -Path .gitignore -Value (Get-Content .\gitignore_additions.txt -Raw)
```

Open your terminal at the project root, and initialize Git only if the folder is not already a repository:

```powershell
git status
```

If Git reports that it is not a repository:

```powershell
git init
```

Check whether credentials or datasets were previously tracked:

```powershell
git ls-files -- .env .streamlit/secrets.toml data venv
```

There should be no output. If files are listed, stop and review them before publishing. Ignoring a previously committed secret does not remove it from Git history. Rotate any credentials that were exposed.

## 2. Stage project files

Use an explicit allowlist of source files. Do not use git add . for the first push.

```powershell
git add -- README.md requirements.txt .env.example .gitignore GITHUB_SETUP.md app.py
git add -- src sql semantic .streamlit/config.toml
git add -- run_pipeline.py rebuild_warehouse.py check_olist.py compare_rebuild.py benchmark_warehouse.py
git add -- ETL_GUIDE.md WAREHOUSE_REBUILD_GUIDE.md requirements-etl.txt
git diff --cached --stat
git status --short
```

If a file is absent, omit that filename and stage the others. Review every staged file before committing, especially Python and SQL code, for hardcoded passwords, keys, personal information or unwanted files. Retain your original notebooks locally. If publishing them later, clear execution outputs, remove credentials and local paths, and stage the cleaned copies explicitly.

```powershell
git diff --cached
```

Press q to exit the pager.

## 3. Create the GitHub repository

Visit https://github.com/new and create an empty repository. Suggested name: olist-intelligence.

Suggested description: AI-powered self-service e-commerce analytics using PostgreSQL, a governed semantic layer, Gemini Text-to-SQL, and Streamlit dashboards.

A private repository is suitable during preparation. Make it public when you have reviewed the staged files and are ready to share the project. If you intend to push an existing local repository, leave GitHub's initial README, .gitignore and license options unchecked.

## 4. Commit and push

```powershell
git commit -m "Build Olist semantic analytics platform"
git branch -M main
git remote -v
```

If there is no existing origin, add the actual repository HTTPS URL copied from GitHub:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/olist-intelligence.git
git push -u origin main
```

If origin already exists, check that it points to the intended repository before pushing. Authenticate through GitHub's prompt as needed. Never put passwords or access tokens into commands, files or this chat.

## 5. Link the application

After creating the repository, update GITHUB_URL in your private .env to the actual repository page URL. PORTFOLIO_URL can remain empty until your portfolio is published. Restart Streamlit to refresh its links.

Take a screenshot of the latest dashboard without secrets and optionally add it as docs/dashboard.png. Then add a Markdown image below the README introduction, stage the new screenshot and updated README, and commit again.

## Next: deployment

Streamlit hosting cannot access PostgreSQL on your local localhost. A hosted or otherwise reachable database and secure connection settings are needed before publishing the live dashboard. Preserve the locally working original database while preparing deployment.
