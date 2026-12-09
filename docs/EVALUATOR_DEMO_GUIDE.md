# Evaluator Demo & Setup Guide (3-Role DevOps & MLOps Project)

Use this guide to run the complete **Developer -> Tester -> IT Ops** workflow end-to-end on [`https://github.com/HARSHITHGOWDAKR/DevOps`](https://github.com/HARSHITHGOWDAKR/DevOps), either solo (for interviews/portfolio) or with a 3-member team.

---

## Part A: One-Time GitHub & Live Server Setup

### 1. Create Your Hugging Face Token (For Automatic Live Deployment on `main`)
1. Log in to [Hugging Face](https://huggingface.co/) and go to **Settings -> Access Tokens -> Create new token** with **Write** permission (name it e.g. `github-actions-deploy`).
2. In your GitHub repo (`https://github.com/HARSHITHGOWDAKR/DevOps`), go to **Settings -> Secrets and variables -> Actions**:
   - Under **Secrets**, add **`HF_TOKEN`** = your Hugging Face Write token.
   - *(Optional)* Under **Variables**, add **`HF_SPACE_ID`** = `HARSHITHGOWDAKR/alzheimer-mri-devops` (this is already the default).
   - *(Optional)* Under **Secrets**, add **`MODEL_DOWNLOAD_URL`** if you host a trained `alzheimer_final_99.keras` file (e.g., via a GitHub Release asset). When omitted, the container automatically initializes a fallback 4-class Keras model so the live UI stays online.

### 2. Configure Branch Protection & Environments on GitHub
1. **Branch Protection (`Settings -> Branches -> Add branch protection rule` for `main` and `dev`)**:
   - Check **Require a pull request before merging**
     - *Running solo?* Set **Required approvals** to **`0`** (GitHub does not allow a PR author to approve their own PR, so required status checks act as the automated gate).
     - *Running with a team?* Set **Required approvals** to **`1`** and check **Require review from Code Owners** ([`.github/CODEOWNERS`](../.github/CODEOWNERS)).
   - Check **Require status checks to pass before merging** -> select `CI - Lint & Unit Tests (Dev + Tester)` and `CI - Ansible IaC Syntax Check (IT Ops)`.
2. **GitHub Environments (`Settings -> Environments`)**:
   - Create `staging` environment (auto-runs Docker Staging + Newman + OWASP ZAP).
   - Create `production` environment (auto-deploys to Hugging Face Spaces on merge to `main`, or add **Required reviewers** if you want a manual IT Ops approval gate with a teammate).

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
   - `deploy-production`: verifies the Ansible production playbook (`--check`) and deploys the updated app live to **Hugging Face Spaces** (`https://harshithgowdakr-alzheimer-mri-devops.hf.space`).
3. Open the live URL (`https://harshithgowdakr-alzheimer-mri-devops.hf.space`), test a sample MRI scan, and explain the `/health`, `/predict`, and `/metrics` endpoints!
