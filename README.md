# Project Boilerplate

> **Note:** For instructions on setting up a Generative AI project using this boilerplate, see [config/GENAI_SETUP.md](config/GENAI_SETUP.md).

> For automated AI-powered code reviews on pull requests, see the **[PR-Agent Setup Guide](./PR_AGENT_SETUP.md)**.

## Required Changes

- `project/`: change `project` with actual project name.
- `project/celery.py`: change `project` with actual project name.
- `project/core/api/v1/urls.py`: change `project` with actual project name.
- `project/core/api/v1/views.py`: change `project` with actual project name.
- `project/core/middleware/logging.py`: change `project` with actual project name.
- `project/core/apps.py`: change `project` with actual project name.
- `project/users/apps.py`: change `project` with actual project name.
- `project/users/migrations/0001_initial.py`: change `project` with actual project name.
- `config/settings/base.py`: change `project` with actual project name.
- `config/settings/sentry.py`: change `project` with actual project name.
- `config/env/.env.example`: change `project` with actual project name.
- `pyproject.toml`: change `project` with actual project name.
- `tasks.yml`: change following in ansible-playbook
  - `<host-group-name>`: specify host group name
  - `<repo-url>`: specify repository URL
  - `<branch-name>`: specify branch name
  - `<project-dir>`: specify project directory/path to clone into
  - `<make-target>`: specify target name for `make` command
  - `<env-name>`: specify environment name
- `docker-compose.dev.yml`: change `project` with actual project name in volumes section.
- `docker-compose.stage.yml`: change `project` with actual project name in volumes section.
- `README.md`: remove section "Required Changes"

### Environment Setup

#### 1. Infisical Setup (Secret Management)

- Create a new project on [Infisical](https://infisical.com)
- Create a folder named `ENV` and add all app secrets under it (e.g. `DJANGO_SECRET_KEY`, `DATABASE_URL`, `DB_PASSWORD`, `POSTGRES_PASSWORD`, etc.) — refer to `config/env/.env.example` for the full list of variables needed per environment
- Go to `Project → Access Control → Machine Identities → Universal Auth` and create a Machine Identity — copy the `CLIENT_ID` and `CLIENT_SECRET`

#### 2. Local `.env` File

- Copy the example file: `cp config/env/.env.example .env`
- `.env` should contain **only** the Infisical bootstrap credentials — all other secrets live in Infisical cloud:

```
INFISICAL_HOST=https://your-infisical-host.com
INFISICAL_PROJECT_ID=<your-project-id>
INFISICAL_PROJECT_SLUG=<your-project-slug>
INFISICAL_ENVIRONMENT_SLUG=dev        # change to staging/prod on respective servers
INFISICAL_SECRET_PATH=/
INFISICAL_CLIENT_ID=<your-client-id>
INFISICAL_CLIENT_SECRET=<your-client-secret>
```

> The Infisical agent sidecar reads these credentials at startup, fetches all secrets, and writes them to a shared volume. App containers source that file before launching — no secrets are baked into images or committed to git. See `Infisical_agent.md` for full architecture details.

### Pre Commit Hook

- Install pre-commit package: `pip3 install pre-commit`
- Activate pre-commit hook: `pre-commit install`

## Commands

### To add a new package

- put your package name & version in appropriate `config/requirements/*.in` file
- run `make cr`

### (dev | stage | prod) ENV. Specific Commands

replace \* with appropriate ENV. name

- `make *.build` : build containers
- `make *.up.d` : start containers in detached mode
- `make *.up` : start containers in attached mode
- `make *.down` : stop containers and remove networks
- `make *.restart` : firsts stop containers then start again
- `make *.logs` : attach to log console of containers
- `make *.dcshell` : open django container shell
- `make *.dshell` : open django shell
- `make *.ipshell` : open django ipython shell
- `make *.makemigrations` : run `makemigrations` command in django container
- `make *.migrate` : run `migrate` command in django container
- `make *.collectstatic`: run `collectstatic` command in django container
- `make *.psql` : run `psql` in postgres container
- `make *.rediscli` : run `redis cli` in redis container

### Common Commands

- `make cr` : compile requirements
- `make test` : run Django tests
- `make *.attach` : attach to specified container

## Enable SSL with Certbot

### (stage|prod)

1. update domain in `config/nginx/(stage|prod).conf`
2. specify domain, mode, and compose file for `init-letsencrypt.sh`

```
sudo ./init-letsencrypt.sh <domain> <mode> <docker-compose-file>
sudo ./init-letsencrypt.sh example.org 1 docker-compose.stage.yml # will fetch dummy certificates for specified domain
sudo ./init-letsencrypt.sh example.org 0 docker-compose.stage.yml # will fetch real certificates for specified domain
```
