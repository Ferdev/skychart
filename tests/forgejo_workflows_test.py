"""Contract for the Forgejo Actions copies of the GitHub workflows.

Forgejo runs `.forgejo/workflows` and ignores `.github/workflows` once the first
exists, so every GitHub workflow needs a Forgejo copy that follows the rules of
the self-hosted runner pool on git.ferdev.com.
"""

import base64
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import textwrap

import pytest


ROOT = Path(__file__).resolve().parents[1]
GITHUB_DIR = ROOT / ".github" / "workflows"
FORGEJO_DIR = ROOT / ".forgejo" / "workflows"
RUNNER_POOL = "[self-hosted, linux, x64, apps-shared, ubuntu-24]"

# Actions mirrored on git.ferdev.com.
MIRRORED_ACTIONS = {
    "actions/cache",
    "actions/checkout",
    "actions/setup-node",
    "browser-actions/setup-chrome",
    "docker/login-action",
    "docker/setup-buildx-action",
    "docker/setup-qemu-action",
    "erlef/setup-beam",
    "nanasess/setup-chromedriver",
    "ruby/setup-ruby",
    "webfactory/ssh-agent",
}
# The action that docs/forgejo-actions.md asks to mirror before the switch.
# actions/upload-artifact v4 and later stop on a server that is not GitHub.
UPLOAD_ARTIFACT_COMMIT = "cb8afe72b42edc798abfb8fcb556cf660d894245"
ACTIONS_TO_MIRROR = {"forgejo/upload-artifact"}

# Steps renamed on purpose in the Forgejo copies.
RENAMED_STEPS = {"Log in to GHCR": "Log in to the Forgejo registry"}


def workflow_names():
    return sorted(path.name for path in GITHUB_DIR.glob("*.yml"))


def forgejo_source(name):
    return (FORGEJO_DIR / name).read_text(encoding="utf-8")


def step_names(source):
    return re.findall(r"^\s*- name:\s*(.+?)\s*$", source, flags=re.MULTILINE)


def test_every_github_workflow_has_a_forgejo_copy():
    github = set(workflow_names())
    forgejo = {path.name for path in FORGEJO_DIR.glob("*.yml")}

    assert github, "expected GitHub workflows to copy"
    assert github == forgejo


@pytest.mark.parametrize("name", workflow_names())
def test_forgejo_copy_starts_with_a_comment_that_lists_the_differences(name):
    lines = forgejo_source(name).splitlines()

    assert lines[0] == f"# Forgejo copy of .github/workflows/{name}."
    assert lines[1] == "# Differences from the GitHub workflow:"
    assert lines[2].startswith("# - ")


@pytest.mark.parametrize("name", workflow_names())
def test_forgejo_jobs_run_on_the_self_hosted_pool_with_ubuntu_24_last(name):
    runs_on = re.findall(r"^\s*runs-on:\s*(.+?)\s*$", forgejo_source(name), flags=re.MULTILINE)
    github_jobs = re.findall(r"^\s*runs-on:", (GITHUB_DIR / name).read_text(encoding="utf-8"), flags=re.MULTILINE)

    assert len(runs_on) == len(github_jobs) > 0
    assert set(runs_on) == {RUNNER_POOL}


@pytest.mark.parametrize("name", workflow_names())
def test_forgejo_copy_uses_no_github_only_features(name):
    source = forgejo_source(name)
    # The header comment may name what it replaced; the workflow body may not.
    body = "\n".join(line for line in source.splitlines() if not line.lstrip().startswith("#"))

    assert not re.search(r"^\s*services:", body, flags=re.MULTILINE)
    assert "job.services" not in body
    assert not re.search(r"^\s*environment:", body, flags=re.MULTILINE)
    for forbidden in ("ghcr.io", "github.token", "GITHUB_TOKEN", "GITHUB_STEP_SUMMARY", "packages: write", "attest"):
        assert forbidden not in body, forbidden
    assert not re.search(r"(^|[\s;&|(])gh\s", body, flags=re.MULTILINE)
    assert "runner.temp" not in body


@pytest.mark.parametrize("name", workflow_names())
def test_forgejo_copy_only_uses_actions_available_on_forgejo(name):
    actions = set(
        re.findall(r"^\s*(?:- )?uses:\s*([\w.-]+/[\w.-]+)[^@\s]*@", forgejo_source(name), flags=re.MULTILINE)
    )

    assert actions <= MIRRORED_ACTIONS | ACTIONS_TO_MIRROR


@pytest.mark.parametrize("name", workflow_names())
def test_forgejo_copy_keeps_every_github_step(name):
    github_steps = [RENAMED_STEPS.get(step, step) for step in step_names((GITHUB_DIR / name).read_text(encoding="utf-8"))]
    forgejo_steps = step_names(forgejo_source(name))

    missing = [step for step in github_steps if step not in forgejo_steps]
    assert missing == []
    # The GitHub order stays the same.
    positions = [forgejo_steps.index(step) for step in github_steps]
    assert positions == sorted(positions)


@pytest.mark.parametrize("name", workflow_names())
def test_setup_guide_lists_every_secret_and_variable(name):
    body = "\n".join(line for line in forgejo_source(name).splitlines() if not line.lstrip().startswith("#"))
    read = {
        (setting, {"secrets": "secret", "vars": "variable"}[kind])
        for expression in re.findall(r"\$\{\{.*?\}\}", body)
        for kind, setting in re.findall(r"\b(secrets|vars)\.(\w+)", expression)
    }
    guide = (ROOT / "docs" / "forgejo-actions.md").read_text(encoding="utf-8")
    section = guide.split(f"### `{name}`\n", 1)[1].split("\n### ", 1)[0]

    assert set(re.findall(r"^\| `(\w+)` \| (secret|variable) \| \S", section, flags=re.MULTILINE)) == read


@pytest.mark.parametrize("name", ["ci.yml", "catalog-bulk-upload.yml"])
def test_artifact_uploads_use_the_mirror_that_the_setup_guide_names(name):
    guide = (ROOT / "docs" / "forgejo-actions.md").read_text(encoding="utf-8")

    assert re.findall(r"uses:\s*(\S*upload-artifact\S*)", forgejo_source(name)) == [
        f"forgejo/upload-artifact@{UPLOAD_ARTIFACT_COMMIT}"
    ]
    assert "`https://code.forgejo.org/forgejo/upload-artifact`" in guide
    assert "`https://git.ferdev.com/forgejo/upload-artifact`" in guide
    assert f"`{UPLOAD_ARTIFACT_COMMIT}`" in guide


def test_forgejo_host_writers_share_one_concurrency_group():
    for name in ("deploy.yml", "deploy-production.yml", "catalog-tiles.yml"):
        source = forgejo_source(name)
        assert "group: skychart-deploy-host" in source
        assert "cancel-in-progress: false" in source


def test_forgejo_ci_starts_and_removes_postgres_explicitly():
    source = forgejo_source("ci.yml")
    steps = step_names(source)

    assert "POSTGRES_CONTAINER: skychart-ci-pg-${{ github.run_id }}-test" in source
    assert "-p 127.0.0.1:5432:5432" in source
    assert re.search(r"docker run -d --name \"\$POSTGRES_CONTAINER\"[^\n]*\\\n(?:.*\\\n)*\s*postgres:16\n", source)
    assert 'pg_isready -h 127.0.0.1 -U postgres' in source
    assert "for attempt in $(seq 1 30); do" in source

    assert steps.index("Start Postgres") < steps.index("Run Phoenix tests")
    assert steps[-1] == "Stop Postgres"
    stop = source[source.index("- name: Stop Postgres"):]
    assert "if: always()" in stop
    assert 'docker rm -f "$POSTGRES_CONTAINER"' in stop


@pytest.mark.parametrize(
    ("name", "image_env"),
    [
        ("deploy.yml", "KAMAL_STAGING_IMAGE: fer/skychart-staging"),
        ("deploy-production.yml", "KAMAL_IMAGE: fer/skychart"),
        ("catalog-tiles.yml", "KAMAL_IMAGE: fer/skychart"),
    ],
)
def test_forgejo_deploys_use_the_forgejo_registry(name, image_env):
    source = forgejo_source(name)

    assert "KAMAL_REGISTRY_SERVER: git.ferdev.com" in source
    assert "KAMAL_REGISTRY_USERNAME: ${{ vars.KAMAL_REGISTRY_USERNAME }}" in source
    assert "KAMAL_REGISTRY_PASSWORD: ${{ secrets.KAMAL_REGISTRY_PASSWORD }}" in source
    assert image_env in source
    assert re.search(r"for v in KAMAL_REGISTRY_USERNAME KAMAL_REGISTRY_PASSWORD ", source)


@pytest.mark.parametrize("name", ["deploy.yml", "deploy-production.yml"])
def test_forgejo_deploys_log_in_to_the_forgejo_registry(name):
    source = forgejo_source(name)
    login = source[source.index("- name: Log in to the Forgejo registry"):]
    login = login[: login.index("\n\n")]

    assert "registry: git.ferdev.com" in login
    assert "username: ${{ vars.KAMAL_REGISTRY_USERNAME }}" in login
    assert "password: ${{ secrets.KAMAL_REGISTRY_PASSWORD }}" in login


def test_forgejo_staging_deploy_keeps_retention_and_storage_order():
    workflow = forgejo_source("deploy.yml")

    assert 'MINIMUM_DEPLOY_FREE_GIB: "6"' in workflow
    assert workflow.count("kamal prune all -d staging") == 2
    pre_prune = workflow.index("kamal prune all -d staging")
    storage_check = workflow.index("bash scripts/verify_deploy_storage.sh")
    deploy = workflow.index("kamal redeploy -d staging")
    smoke = workflow.index("curl -fsS https://staging.skychart.org/api/health")
    post_prune = workflow.rindex("kamal prune all -d staging")
    assert pre_prune < storage_check < deploy < smoke < post_prune


def test_forgejo_python_steps_call_python3():
    for name in workflow_names():
        body = forgejo_source(name)
        assert not re.search(r"(^|\s)python\s+(-m|-\s)", body, flags=re.MULTILINE), name


RENDER_KAMAL_CONFIG = r"""
require "erb"
require "json"
require "yaml"
out = {}
ARGV.each do |path|
  out[File.basename(path)] = YAML.safe_load(ERB.new(File.read(path)).result, aliases: true)
end
puts JSON.dump(out)
"""


def render_kamal_config(extra_env):
    ruby = shutil.which("ruby")
    if ruby is None:
        pytest.skip("ruby is needed to render the Kamal ERB config")
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("KAMAL_") and key != "COMMUNITY_ENABLED"
    }
    env.update({"DEPLOY_HOST": "deploy.example", "DEPLOY_USER": "deploy"})
    env.update(extra_env)
    result = subprocess.run(
        [ruby, "-e", RENDER_KAMAL_CONFIG, str(ROOT / "config" / "deploy.yml"), str(ROOT / "config" / "deploy.staging.yml")],
        capture_output=True,
        check=True,
        env=env,
        text=True,
    )
    return json.loads(result.stdout)


def test_kamal_config_defaults_keep_the_github_registry():
    config = render_kamal_config({})

    assert config["deploy.yml"]["image"] == "ferdev/skychart"
    assert config["deploy.yml"]["registry"]["server"] == "ghcr.io"
    assert config["deploy.yml"]["registry"]["username"] == "ferdev"
    assert config["deploy.yml"]["registry"]["password"] == ["KAMAL_REGISTRY_PASSWORD"]
    assert config["deploy.staging.yml"]["image"] == "ferdev/skychart-staging"


def test_kamal_config_reads_the_forgejo_registry_from_env():
    config = render_kamal_config(
        {
            "KAMAL_REGISTRY_SERVER": "git.ferdev.com",
            "KAMAL_REGISTRY_USERNAME": "fer",
            "KAMAL_IMAGE": "fer/skychart",
            "KAMAL_STAGING_IMAGE": "fer/skychart-staging",
        }
    )

    assert config["deploy.yml"]["image"] == "fer/skychart"
    assert config["deploy.yml"]["registry"]["server"] == "git.ferdev.com"
    assert config["deploy.yml"]["registry"]["username"] == "fer"
    assert config["deploy.staging.yml"]["image"] == "fer/skychart-staging"


def run_scripts(source):
    """Return the text of each `run:` script, by step name."""
    scripts = {}
    lines = source.splitlines()
    name = None
    for index, line in enumerate(lines):
        if match := re.match(r"\s*- name:\s*(.+?)\s*$", line):
            name = match[1]
        if match := re.match(r"(\s*)(?:- )?run:\s*(.*)$", line):
            if match[2] != "|":
                scripts[name] = match[2]
                continue
            block = []
            for body in lines[index + 1:]:
                if body.strip() and len(body) - len(body.lstrip()) <= len(match[1]):
                    break
                block.append(body)
            scripts[name] = textwrap.dedent("\n".join(block))
    return scripts


@pytest.mark.parametrize("name", workflow_names())
def test_forgejo_scripts_never_contain_dispatch_input_text(name):
    # The runner pastes an expression into the script before Bash reads it.
    for step, script in run_scripts(forgejo_source(name)).items():
        assert not re.search(r"\$\{\{[^}]*\b(inputs|github\.event|github\.head_ref|github\.ref_name)\b", script), step


def configure_tile_target(tmp_path, **inputs):
    values = {"target_environment": "production", "catalog_version": "v11", "public_base_url": "", "s3_prefix": "", **inputs}
    # Paste inputs into the script as the runner does, so that a script that
    # still holds an input expression executes it.
    script = re.sub(
        r"\$\{\{ inputs\.(\w+)[^}]*\}\}",
        lambda match: values[match[1]],
        run_scripts(forgejo_source("catalog-tiles.yml"))["Configure tile target"],
    )
    github_env = tmp_path / "github_env"
    github_env.write_text("", encoding="utf-8")
    result = subprocess.run(
        ["bash", "-c", script],
        capture_output=True,
        cwd=tmp_path,
        env={
            "PATH": os.environ["PATH"],
            "GITHUB_ENV": str(github_env),
            "POSTGRES_PASSWORD": "fixture",
            "STAGING_DATABASE_URL": "ecto://staging.example/db",
            "DEFAULT_CATALOG_TILE_PUBLIC_BASE_URL": "https://cdn.example/catalog-tiles/v10",
            "CATALOG_TILE_VERSION": values["catalog_version"],
            "REQUESTED_ENVIRONMENT": values["target_environment"],
            "REQUESTED_PUBLIC_BASE_URL": values["public_base_url"],
            "REQUESTED_S3_PREFIX": values["s3_prefix"],
        },
        text=True,
    )
    return result, github_env.read_text(encoding="utf-8").splitlines()


def test_catalog_tile_target_keeps_its_defaults(tmp_path):
    result, written = configure_tile_target(tmp_path)

    assert result.returncode == 0, result.stderr
    assert written == [
        "TARGET_ENVIRONMENT=production",
        "DATABASE_URL=ecto://skychart:fixture@skychart-production-postgres/skychart",
        "CATALOG_TILE_VERSION=v11",
        "CATALOG_TILE_PUBLIC_BASE_URL=https://cdn.example/catalog-tiles/v11",
        "CATALOG_TILE_S3_PREFIX=catalog-tiles/v11",
    ]


@pytest.mark.parametrize("field", ["public_base_url", "s3_prefix"])
@pytest.mark.parametrize("payload", ["$(touch executed)", "`touch executed`", '"; touch executed; "'])
def test_catalog_tile_inputs_are_never_executed(tmp_path, field, payload):
    result, written = configure_tile_target(tmp_path, **{field: payload})

    assert not (tmp_path / "executed").exists()
    assert result.returncode == 0, result.stderr
    assert any(line.endswith(f"={payload}") for line in written)


@pytest.mark.parametrize("field", ["target_environment", "catalog_version", "public_base_url", "s3_prefix"])
@pytest.mark.parametrize("line_break", ["\n", "\r"])
def test_catalog_tile_inputs_cannot_add_job_env_lines(tmp_path, field, line_break):
    result, written = configure_tile_target(tmp_path, **{field: f"staging{line_break}BASH_ENV=/tmp/evil"})

    assert result.returncode == 1
    assert "must be a single line" in result.stdout
    assert written == []


FAKE_BOTO3 = """
import json, os

class Client:
    def _record(self, call, **values):
        with open(os.environ["S3_CALLS"], "a", encoding="utf-8") as handle:
            handle.write(json.dumps([call, values], default=bytes.decode) + "\\n")

    def complete_multipart_upload(self, **values):
        self._record("complete_multipart_upload", **values)

    def head_object(self, **values):
        return {"ContentLength": int(os.environ["STORED_SIZE"])}

    def put_object(self, **values):
        self._record("put_object", **values)

def client(*args, **kwargs):
    return Client()
"""


def complete_bulk_upload(tmp_path, manifest, stored_size="1024"):
    (tmp_path / "boto3.py").write_text(FAKE_BOTO3, encoding="utf-8")
    calls = tmp_path / "s3_calls"
    calls.write_text("", encoding="utf-8")
    script = run_scripts(forgejo_source("catalog-bulk-upload.yml"))["Complete multipart upload and publish manifest"]
    program = script[script.index("<<'PY'\n") + len("<<'PY'\n"): script.rindex("\nPY")]
    result = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True,
        env={
            "PATH": os.environ["PATH"],
            "PYTHONPATH": str(tmp_path),
            "S3_CALLS": str(calls),
            "STORED_SIZE": stored_size,
            "OBJECT_SIZE": "1024",
            "OBJECT_NAME": "gaia_stars.smpk",
            "CATALOG_VERSION": "v11",
            "UPLOAD_ID": "upload",
            "PARTS_BASE64": base64.b64encode(b'{"Parts": []}').decode(),
            "MANIFEST_GZIP_BASE64": base64.b64encode(manifest).decode(),
            "CATALOG_TILE_S3_BUCKET": "bucket",
            "CATALOG_TILE_S3_ENDPOINT_URL": "https://s3.example",
            "AWS_DEFAULT_REGION": "region",
        },
        text=True,
    )
    return result, [json.loads(line) for line in calls.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize(
    "manifest",
    [
        gzip.compress(b'{"version": "v10", "layers": []}'),
        gzip.compress(b'{"version": "v11", '),
        gzip.compress(b'["v11"]'),
        gzip.compress(b'{"version": "v11", "layers": null}'),
        b"not gzip",
    ],
    ids=["other-version", "malformed-json", "not-an-object", "null-layers", "not-gzip"],
)
def test_bulk_upload_writes_nothing_for_an_invalid_manifest(tmp_path, manifest):
    result, calls = complete_bulk_upload(tmp_path, manifest)

    assert result.returncode != 0
    assert calls == []


def test_bulk_upload_publishes_a_valid_manifest_after_the_container(tmp_path):
    manifest = b'{"version": "v11", "layers": [{}], "source_counts": {"gaia_dr3_bulk": 7}}'
    result, calls = complete_bulk_upload(tmp_path, gzip.compress(manifest))

    assert result.returncode == 0, result.stderr
    assert [call for call, _ in calls] == ["complete_multipart_upload", "put_object"]
    assert calls[1][1]["Key"] == "catalog-tiles/v11/manifest.json"
    assert calls[1][1]["Body"] == manifest.decode()
    assert json.loads(result.stdout) == {"version": "v11", "layers": 1, "gaia_sources": 7, "container_bytes": 1024}


def test_bulk_upload_keeps_the_manifest_back_when_the_size_differs(tmp_path):
    result, calls = complete_bulk_upload(tmp_path, gzip.compress(b'{"version": "v11"}'), stored_size="1")

    assert result.returncode != 0
    assert [call for call, _ in calls] == ["complete_multipart_upload"]


def test_staging_and_production_images_stay_in_separate_repositories():
    # Kamal tags both with the git SHA and labels each image with its service,
    # so one shared repository would let one site overwrite the other's image.
    config = render_kamal_config({"KAMAL_IMAGE": "fer/skychart", "KAMAL_STAGING_IMAGE": "fer/skychart-staging"})

    assert config["deploy.yml"]["service"] != config["deploy.staging.yml"]["service"]
    assert config["deploy.yml"]["image"] != config["deploy.staging.yml"]["image"]
