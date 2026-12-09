# Evaluator Demo & Setup Guide (3-Role DevOps & MLOps Project)

Use this guide to run the complete **Developer -> Tester -> IT Ops** workflow end-to-end on [`https://github.com/HARSHITHGOWDAKR/DevOps`](https://github.com/HARSHITHGOWDAKR/DevOps), either solo (for interviews/portfolio) or with a 3-member team.

---

## Part A: One-Time GitHub & Live Server Setup

### 1. Connect Free Live Hosting on Streamlit Community Cloud (Auto-Deploys on Merge to `main`)
1. Go to [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with your **`HARSHITHGOWDAKR`** GitHub account (100% free, no credit card required).
2. Click **Create app** -> **Yup, I have an app**:
   - **Repository:** `HARSHITHGOWDAKR/DevOps`
   - **Branch:** `main`
   - **Main file path:** `code/app.py`
3. Click **Deploy!** (Streamlit Cloud automatically downloads `alzheimer_final_99.keras` from your GitHub Release `v1.0.0` via `configs/params.yaml`).
4. Copy your live `https://<app-name>.streamlit.app` URL and add it in GitHub (`Settings -> Secrets and variables -> Actions -> Variables`) as **`LIVE_APP_URL`** so the CD pipeline health-checks your live server after every merge to `main`.
5. *(Optional)* Add **`MODEL_DOWNLOAD_URL`** under **Actions Secrets** if you want Staging Docker tests to also use your `v1.0.0` release `.keras` file instead of the CI smoke model.

### 2. Configure Branch Protection & Environments on GitHub
1. **Branch Protection (`Settings -> Branches -> Add branch protection rule` for `main` and `dev`)**:
   - Check **Require a pull request before merging**
     - *Running solo?* Set **Required approvals** to **`0`** (GitHub does not allow a PR author to approve their own PR, so required status checks act as the automated gate).
     - *Running with a team?* Set **Required approvals** to **`1`** and check **Require review from Code Owners** ([`.github/CODEOWNERS`](../.github/CODEOWNERS)).
   - Check **Require status checks to pass before merging** -> select `CI - Lint & Unit Tests (Dev + Tester)` and `CI - Ansible IaC Syntax Check (IT Ops)`.
2. **GitHub Environments (`Settings -> Environments`)**:
   - Create `staging` environment (auto-runs Docker Staging + Newman + OWASP ZAP).
   - Create `production` environment (runs Ansible `--check` and verifies `LIVE_APP_URL` after merge to `main`, or add **Required reviewers** if you want a manual IT Ops approval gate with a teammate).

### 3. Optional Secrets (SonarCloud / Local Docker Stack)
- In `Settings -> Secrets and variables -> Actions`, add `SONAR_TOKEN` & `SONAR_HOST_URL` (with repo variable `SONAR_ENABLED=true`) if you want SonarCloud upload alongside `ruff` + `coverage.xml`.
- If running the local Docker Compose stack (`docker compose -f infra/docker-compose.yml up -d --build`), verify containers with `docker compose -f infra/docker-compose.yml ps`.

---

## Part B: Live 3-Role Interview & Demo Walkthrough

### Step 1: Role 1 — Developer (`feature/* -> dev`)
1. Open VS Code showing [`.github/workflows/ci-cd.yml`](../.github/workflows/ci-cd.yml) and [`configs/params.yaml`](../configs/params.yaml).
2. Create a feature branch from `dev`:
   ```powershell
   git checkout dev
   git pull origin dev
   git checkout -b feature/my-update
   ```
3. Make a small code/UI/config change, run `ruff check src code tests` and `pytest`, commit, and push:
   ```powershell
   git add .
   git commit -m "feat: update clinical risk banner threshold"
   git push -u origin feature/my-update
   ```
4. Open a **Pull Request** on GitHub from `feature/my-update` -> `dev`.

### Step 2: Role 2 — Tester (`PR Checks & dev -> main`)
1. In the PR checks tab, show GitHub Actions automatically running:
   - Code lint (`ruff check src code tests`)
   - Unit & API tests (`pytest --cov`)
   - **ML Model Validation** (`python tests/validate_model.py --smoke-inference`)
   - Ansible IaC syntax validation (`ansible-playbook --syntax-check`)
2. Merge `feature/my-update` into `dev`, then open a release **Pull Request** from `dev` -> `main` and watch the PR validation gates pass again.

### Step 3: Role 3 — IT Ops (Automated Live Deployment on Merge to `main`)
1. Merge `dev` -> `main`.
2. Show the CD pipeline executing:
   - `build-and-push-docker`: builds the Docker image and pushes it to **GHCR** (`ghcr.io/harshithgowdakr/alzheimer-mri`).
   - `staging-verify`: runs the container in Staging, executes **Newman** API tests and **OWASP ZAP** security baseline scan, and uploads reports as build artifacts.
   - `deploy-production`: verifies the Ansible production playbook (`--check`) and checks the live **Streamlit Community Cloud** app (`LIVE_APP_URL`), which auto-redeploys on every merge to `main`.
3. Open your live Streamlit URL, test a sample MRI scan, and verify predictions from the trained `EfficientNetB0` model!
