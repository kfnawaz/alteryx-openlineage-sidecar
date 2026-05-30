# alteryx-openlineage-sidecar

Polls the Alteryx Gallery API for completed workflow jobs and emits
[OpenLineage](https://openlineage.io/) `RunEvent`s to the DataCompass receiver.

This is a **standalone service** — it has no dependency on `datacompass-metadata-harvester`.
It is owned by the **Alteryx COE team** (Bravman, Palumbo) for implementation and
non-prod deployment.

---

## Purpose

```
Alteryx Server  ──[Gallery API v1]──►  sidecar  ──[POST RunEvent]──►  DataCompass receiver
```

The sidecar runs as a Kubernetes Deployment, polls Gallery on a configurable
interval, converts each completed (or failed) job into an OpenLineage `RunEvent`,
and forwards it to the DataCompass lineage receiver.

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.13 |
| Poetry | 1.8+ |
| Docker | 24+ |
| kubectl | 1.28+ |
| Alteryx Server | 2022.1+ (Gallery API v1) |

For local development only: `curl`, `make` (optional).

---

## Repository layout

```
alteryx-openlineage-sidecar/
├── config/
│   └── config.yaml.template    ← documented config template
├── src/sidecar/
│   ├── gallery_client.py       ← Alteryx Gallery API v1 client  [COE: implement]
│   ├── event_builder.py        ← job → OpenLineage RunEvent      [COE: implement]
│   ├── emitter.py              ← POST to receiver                [COE: implement]
│   ├── watermark.py            ← last-processed timestamp        [COE: implement]
│   └── main.py                 ← polling loop, entry point       [COE: implement]
├── k8s/
│   ├── deployment.yaml
│   ├── configmap.yaml
│   └── secret.yaml.template
├── tests/
│   ├── test_gallery_client.py
│   ├── test_event_builder.py
│   ├── test_emitter.py
│   └── test_contract.py        ← ACCEPTANCE GATE (COE must pass before handoff)
├── Dockerfile
└── pyproject.toml
```

---

## Configuration

All configuration lives in `config/config.yaml` (mounted via ConfigMap in K8s).
Copy `config/config.yaml.template` as a starting point.

### Full field reference

```yaml
alteryx:
  server_url:              # Base URL of Alteryx Server (no trailing slash)
  api_key:                 # Gallery API key — from K8s Secret
  api_secret:              # Gallery API secret — from K8s Secret
  auth_mode:               # "header" (x-api-key) or "oauth1" (OAuth 1.0a). Default: header
  poll_interval_seconds:   # Poll frequency. Default: 300 (5 min)
  exclude_projects:        # fnmatch patterns for projects to skip (e.g. "*_test")

receiver:
  url:                     # DataCompass receiver endpoint (cluster-internal)
  api_key:                 # Receiver API key — from K8s Secret
  timeout_seconds:         # HTTP request timeout. Default: 30
  retry_attempts:          # Retries on 5xx before giving up. Default: 3

connection_mappings:       # Ordered list of connection → namespace rules
  - connection_name_pattern:   # fnmatch glob against Alteryx connection display name
    namespace_template:        # URI template with {database}, {schema}, {table}, {connection_name}

watermark:
  file_path:               # Path to watermark JSON file on PVC. Default: /data/watermark.json
```

### How to add a new connection mapping

1. Identify the Alteryx connection display name (visible in Designer → Connections or
   Gallery → Admin → Connections).
2. Add a new entry to `connection_mappings` in `k8s/configmap.yaml` **above** the
   catch-all `"*"` entry:
   ```yaml
   - connection_name_pattern: "Oracle - PROD*"
     namespace_template: "oracle://prod-oracle-01.example.com/{database}"
   ```
3. Apply and restart:
   ```bash
   kubectl apply -f k8s/configmap.yaml
   kubectl rollout restart deployment/alteryx-openlineage-sidecar -n datacompass
   ```
4. Monitor logs to confirm the new pattern resolves correctly (look for `namespace_resolved`
   log events).

---

## Local development

```bash
# Install dependencies
poetry install

# Copy and edit config
cp config/config.yaml.template config/config.yaml
# Edit config/config.yaml — set server_url, api_key, api_secret, receiver.url

# Set secrets as env vars
export ALTERYX_API_KEY=your-key
export ALTERYX_API_SECRET=your-secret
export DATACOMPASS_RECEIVER_API_KEY=your-receiver-key
export SIDECAR_CONFIG_PATH=config/config.yaml

# Run the sidecar
poetry run sidecar

# Run tests
poetry run pytest -v

# Type-check
poetry run mypy src/
```

---

## Running the test suite

```bash
poetry run pytest -v
```

All tests in `tests/test_contract.py` are the **acceptance gate**.
They will be RED until the COE team completes the implementation.

`test_contract.py` validates emitted events against the official OpenLineage
RunEvent schema (v2.0.2). Before running tests for the first time, bundle
the schema locally to allow offline CI runs:

```bash
curl -o tests/openlineage_schema.json \
    https://openlineage.io/spec/2-0-2/OpenLineage.json
```

---

## Kubernetes deployment

### 1. Provision secrets

```bash
kubectl create secret generic alteryx-gallery-credentials \
  --from-literal=api-key='<ALTERYX_API_KEY>' \
  --from-literal=api-secret='<ALTERYX_API_SECRET>' \
  -n datacompass

kubectl create secret generic datacompass-receiver-key \
  --from-literal=api-key='<RECEIVER_API_KEY>' \
  -n datacompass
```

### 2. Update ConfigMap

Edit `k8s/configmap.yaml` — replace `<alteryx-server-hostname>` and add any
connection mappings.

### 3. Build and push image

```bash
docker build -t your-registry/alteryx-openlineage-sidecar:1.0.0 .
docker push your-registry/alteryx-openlineage-sidecar:1.0.0
```

Update the `image:` field in `k8s/deployment.yaml`.

### 4. Deploy

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/deployment.yaml
```

### 5. Verify

```bash
# Watch startup logs
kubectl logs -f deployment/alteryx-openlineage-sidecar -n datacompass

# Confirm pod is running
kubectl get pods -l app=alteryx-openlineage-sidecar -n datacompass

# Check watermark file is being written
kubectl exec -it <pod-name> -n datacompass -- cat /data/watermark.json
```

---

## Verifying events reach the receiver

Events emitted by the sidecar can be verified in two ways:

**1. Sidecar logs** — a successful emit logs at INFO level:
```json
{"event": "event_emitted", "job_id": "...", "event_type": "COMPLETE", "workflow": "Finance ETL"}
```

**2. DataCompass receiver** — query the DataCompass lineage graph for the
`alteryx://<server-hostname>` namespace. Contact the DataCompass team for
access to the lineage UI or API.

**3. Direct receiver curl** (non-prod only):
```bash
curl -X POST https://openlineage-receiver.datacompass.svc.cluster.local/api/v1/lineage \
  -H "Authorization: ApiKey <receiver-key>" \
  -H "Content-Type: application/json" \
  -d @tests/fixtures/sample_event.json
```

---

## Handoff criteria (COE → DataCompass)

Before handing back to the DataCompass team, the COE team must:

1. **Pass `test_contract.py`** — `poetry run pytest tests/test_contract.py -v` all GREEN.
2. **Pass the full test suite** — `poetry run pytest -v` all GREEN.
3. **Deploy to non-prod** and confirm events appear in the DataCompass non-prod environment.
4. **Document** any deviations from this scaffold (e.g. auth mode, additional dependencies).

---

## Contact

**DataCompass team questions** — open a ticket in the `#datacompass-platform` Slack channel
or tag `@datacompass-platform` in the repository.

**Alteryx COE implementation** — Bravman, Palumbo.
