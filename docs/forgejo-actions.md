# Forgejo Actions setup

What git.ferdev.com needs before this repository switches from GitHub to
Forgejo. `tests/forgejo_workflows_test.py` checks that the lists below match
`.forgejo/workflows/`.

## Mirror one action

| | |
|---|---|
| Copy from | `https://code.forgejo.org/forgejo/upload-artifact` |
| Copy to | `https://git.ferdev.com/forgejo/upload-artifact` (public, in a new `forgejo` organization) |
| Must contain | commit `cb8afe72b42edc798abfb8fcb556cf660d894245` (tag `v5`) |

`ci.yml` uses it to keep the browser-test diagnostics of a failed run, and
`catalog-bulk-upload.yml` uses it to publish the multipart upload plan. The
mirror did not exist on 2026-12-28.

Do not mirror `actions/upload-artifact` for this: from v4 on it stops with
`GHESNotSupportedError` when the server is not GitHub. The Forgejo copy is
upstream v5.0.0 with only that check removed.

## Secrets and variables

Set each name at repository level: Forgejo has no deployment environments, so
this includes names that GitHub holds in the `production` or `staging`
environment. "GitHub" means the same value as the GitHub secret or variable of
that name. An optional variable that is not set on GitHub stays unset.

### `availability.yml`

No secrets and no variables.

### `catalog-bulk-upload.yml`

| Name | Kind | Source |
|---|---|---|
| `CATALOG_TILE_AWS_ACCESS_KEY_ID` | secret | GitHub |
| `CATALOG_TILE_AWS_SECRET_ACCESS_KEY` | secret | GitHub |
| `CATALOG_TILE_S3_ACL` | variable | GitHub |
| `CATALOG_TILE_S3_BUCKET` | variable | GitHub |
| `CATALOG_TILE_S3_ENDPOINT_URL` | variable | GitHub |
| `CATALOG_TILE_S3_REGION` | variable | GitHub |

### `catalog-tiles.yml`

| Name | Kind | Source |
|---|---|---|
| `ANALYTICS_HASH_SALT` | secret | GitHub |
| `CATALOG_TILE_AWS_ACCESS_KEY_ID` | secret | GitHub |
| `CATALOG_TILE_AWS_SECRET_ACCESS_KEY` | secret | GitHub |
| `DEPLOY_HOST` | secret | GitHub |
| `DEPLOY_USER` | secret | GitHub |
| `KAMAL_REGISTRY_PASSWORD` | secret | New value: a password or token for the git.ferdev.com registry |
| `POSTGRES_PASSWORD` | secret | GitHub |
| `SECRET_KEY_BASE` | secret | GitHub |
| `SENTRY_DSN` | secret | GitHub |
| `SSH_KNOWN_HOSTS` | secret | GitHub |
| `SSH_PRIVATE_KEY` | secret | GitHub |
| `STAGING_DATABASE_URL` | secret | GitHub |
| `CATALOG_TILE_CARRY_FORWARD_MANIFEST_URL` | variable | GitHub |
| `CATALOG_TILE_MANIFEST_URL` | variable | GitHub |
| `CATALOG_TILE_PUBLIC_BASE_URL` | variable | GitHub |
| `CATALOG_TILE_S3_ACL` | variable | GitHub |
| `CATALOG_TILE_S3_BUCKET` | variable | GitHub |
| `CATALOG_TILE_S3_ENDPOINT_URL` | variable | GitHub |
| `CATALOG_TILE_S3_REGION` | variable | GitHub |
| `KAMAL_REGISTRY_USERNAME` | variable | New: `fer` |

### `ci.yml`

No secrets and no variables.

### `deploy-production.yml`

| Name | Kind | Source |
|---|---|---|
| `ANALYTICS_HASH_SALT` | secret | GitHub |
| `DEPLOY_HOST` | secret | GitHub |
| `DEPLOY_USER` | secret | GitHub |
| `KAMAL_REGISTRY_PASSWORD` | secret | New value: a password or token for the git.ferdev.com registry |
| `POSTGRES_PASSWORD` | secret | GitHub |
| `PRODUCTION_ANSWER_FLIGHTS_API_KEY` | secret | GitHub |
| `PRODUCTION_COMMUNITY_ADMIN_EMAILS` | secret | GitHub |
| `PRODUCTION_COMMUNITY_BACKUP_ACCESS_KEY_ID` | secret | GitHub |
| `PRODUCTION_COMMUNITY_BACKUP_SECRET` | secret | GitHub |
| `PRODUCTION_COMMUNITY_BACKUP_SECRET_ACCESS_KEY` | secret | GitHub |
| `PRODUCTION_COMMUNITY_DATABASE_URL` | secret | GitHub |
| `PRODUCTION_COMMUNITY_MAIL_TOKEN` | secret | GitHub |
| `PRODUCTION_COMMUNITY_S3_ACCESS_KEY_ID` | secret | GitHub |
| `PRODUCTION_COMMUNITY_S3_BUCKET` | secret | GitHub |
| `PRODUCTION_COMMUNITY_S3_SECRET_ACCESS_KEY` | secret | GitHub |
| `PRODUCTION_COMMUNITY_SECRET` | secret | GitHub |
| `SECRET_KEY_BASE` | secret | GitHub |
| `SENTRY_DSN` | secret | GitHub |
| `SSH_KNOWN_HOSTS` | secret | GitHub |
| `SSH_PRIVATE_KEY` | secret | GitHub |
| `CATALOG_TILE_MANIFEST_URL` | variable | GitHub |
| `KAMAL_REGISTRY_USERNAME` | variable | New: `fer` |
| `PRODUCTION_ANSWER_FLIGHTS_DAILY_USD` | variable | GitHub |
| `PRODUCTION_ANSWER_FLIGHTS_MODEL` | variable | GitHub |
| `PRODUCTION_COMMUNITY_BACKUP_ENDPOINT` | variable | GitHub |
| `PRODUCTION_COMMUNITY_BACKUP_URI` | variable | GitHub |
| `PRODUCTION_COMMUNITY_ENABLED` | variable | GitHub |
| `PRODUCTION_COMMUNITY_MAIL_FROM` | variable | GitHub |
| `PRODUCTION_COMMUNITY_MAIL_URL` | variable | GitHub |
| `PRODUCTION_COMMUNITY_MEDIA_URL` | variable | GitHub |
| `PRODUCTION_COMMUNITY_ORIGIN` | variable | GitHub |
| `PRODUCTION_COMMUNITY_POOL_SIZE` | variable | GitHub |
| `PRODUCTION_COMMUNITY_S3_ENDPOINT` | variable | GitHub |
| `PRODUCTION_COMMUNITY_S3_REGION` | variable | GitHub |

### `deploy.yml`

| Name | Kind | Source |
|---|---|---|
| `ANALYTICS_HASH_SALT` | secret | GitHub |
| `DEPLOY_HOST` | secret | GitHub |
| `DEPLOY_USER` | secret | GitHub |
| `KAMAL_REGISTRY_PASSWORD` | secret | New value: a password or token for the git.ferdev.com registry |
| `SECRET_KEY_BASE` | secret | GitHub |
| `SENTRY_DSN` | secret | GitHub |
| `SSH_KNOWN_HOSTS` | secret | GitHub |
| `SSH_PRIVATE_KEY` | secret | GitHub |
| `STAGING_ANSWER_FLIGHTS_API_KEY` | secret | GitHub |
| `STAGING_COMMUNITY_ADMIN_EMAILS` | secret | GitHub |
| `STAGING_COMMUNITY_BACKUP_ACCESS_KEY_ID` | secret | GitHub |
| `STAGING_COMMUNITY_BACKUP_SECRET` | secret | GitHub |
| `STAGING_COMMUNITY_BACKUP_SECRET_ACCESS_KEY` | secret | GitHub |
| `STAGING_COMMUNITY_DATABASE_URL` | secret | GitHub |
| `STAGING_COMMUNITY_MAIL_TOKEN` | secret | GitHub |
| `STAGING_COMMUNITY_S3_ACCESS_KEY_ID` | secret | GitHub |
| `STAGING_COMMUNITY_S3_BUCKET` | secret | GitHub |
| `STAGING_COMMUNITY_S3_SECRET_ACCESS_KEY` | secret | GitHub |
| `STAGING_COMMUNITY_SECRET` | secret | GitHub |
| `STAGING_DATABASE_URL` | secret | GitHub |
| `KAMAL_REGISTRY_USERNAME` | variable | New: `fer` |
| `STAGING_ANSWER_FLIGHTS_DAILY_USD` | variable | GitHub |
| `STAGING_ANSWER_FLIGHTS_MODEL` | variable | GitHub |
| `STAGING_CATALOG_TILE_MANIFEST_URL` | variable | GitHub |
| `STAGING_COMMUNITY_BACKUP_ENDPOINT` | variable | GitHub |
| `STAGING_COMMUNITY_BACKUP_URI` | variable | GitHub |
| `STAGING_COMMUNITY_ENABLED` | variable | GitHub |
| `STAGING_COMMUNITY_MAIL_FROM` | variable | GitHub |
| `STAGING_COMMUNITY_MAIL_URL` | variable | GitHub |
| `STAGING_COMMUNITY_MEDIA_URL` | variable | GitHub |
| `STAGING_COMMUNITY_ORIGIN` | variable | GitHub |
| `STAGING_COMMUNITY_POOL_SIZE` | variable | GitHub |
| `STAGING_COMMUNITY_S3_ENDPOINT` | variable | GitHub |
| `STAGING_COMMUNITY_S3_REGION` | variable | GitHub |
