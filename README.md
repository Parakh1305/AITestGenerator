<div align="center">

# 🧪 AI-Assisted API Test Generator

**Turn an OpenAPI spec into a full RestAssured or Playwright test suite — automatically.**

Parses your API's OpenAPI/Swagger definition, sends each endpoint to an LLM (Gemini or Claude),
and generates ready-to-run test code covering positive, negative, boundary, and auth scenarios —
so edge cases stop getting skipped under deadline pressure.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_API-free_tier-4285F4?logo=googlegemini&logoColor=white)
![Claude](https://img.shields.io/badge/Claude_API-optional-CC785C?logo=anthropic&logoColor=white)
![RestAssured](https://img.shields.io/badge/RestAssured-Java-25A162)
![Playwright](https://img.shields.io/badge/Playwright-TypeScript-2EAD33?logo=playwright&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

</div>

---

## 📖 Table of Contents

- [Why this exists](#-why-this-exists)
- [How it works](#-how-it-works)
- [Setup](#-setup)
- [Usage](#-usage)
- [Hitting a specific API](#-hitting-a-specific-api)
- [Auth headers](#-auth-headers)
- [Example output](#-example-output)
- [Project structure](#-project-structure)
- [Tech stack](#-tech-stack)
- [Roadmap](#-roadmap)

---

## 🎯 Why this exists

Writing API test cases by hand is repetitive, and the first thing to get cut under
time pressure is edge-case coverage — invalid types, missing required fields, boundary
values, auth failures. This tool closes that gap: point it at an OpenAPI spec and it
designs and writes the test code for you, covering:

| Category | What it catches |
|---|---|
| ✅ **Positive** | Happy-path requests with valid data |
| ❌ **Negative** | Missing fields, wrong types, invalid enums |
| 📏 **Boundary** | Empty strings, max length, zero/negative values, integer overflow |
| 🔐 **Auth** | Status-code and header assertions for protected endpoints |

---

## ⚙️ How it works

```
 OpenAPI Spec (YAML/JSON)
          │
          ▼
 ┌─────────────────────┐
 │  spec_parser.py      │  extracts endpoints, params, schemas, servers
 └──────────┬───────────┘
            ▼
 ┌─────────────────────┐
 │  test_generator.py   │  builds a structured prompt per endpoint
 └──────────┬───────────┘
            ▼
 ┌─────────────────────┐
 │ gemini_client.py     │  calls the LLM, gets back
 │  claude_client.py    │  JSON-structured test cases
 └──────────┬───────────┘
            ▼
 ┌─────────────────────┐
 │  java_renderer.py    │  renders → RestAssured (.java)
 │  playwright_renderer │  renders → Playwright (.spec.ts)
 └──────────┬───────────┘
            ▼
     output/*.java or *.spec.ts
     + generation_report.json
```

---

## 🚀 Setup

```bash
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and add your key. **Gemini is the default provider** — it has a genuinely
free tier (no credit card required):

```dotenv
GEMINI_API_KEY=your-key-here        # get one at https://aistudio.google.com/app/apikey
GEMINI_MODEL=gemini-flash-latest
```

Claude is also supported if you'd rather use it (`--provider claude`, requires an
Anthropic API key with billing enabled).

---

## ▶️ Usage

```bash
# Gemini (free) + RestAssured — default
python src/main.py --spec examples/sample_openapi.yaml --out output/

# Claude instead of Gemini
python src/main.py --spec examples/sample_openapi.yaml --out output/ --provider claude

# Playwright (TypeScript) instead of RestAssured
python src/main.py --spec examples/sample_openapi.yaml --out output/ --framework playwright
```

This writes one test file per API tag/resource into `output/`
(`*ApiTest.java` for RestAssured, `*.spec.ts` for Playwright), plus a
`generation_report.json` summarizing endpoint and test-case counts.

| Flag | Purpose | Default |
|---|---|---|
| `--spec` | Path to your OpenAPI YAML/JSON | *required* |
| `--out` | Output directory | `output/` |
| `--framework` | `restassured` or `playwright` | `restassured` |
| `--provider` | `gemini` or `claude` | `gemini` |
| `--base-url` | Override target API host | spec's `servers` field |
| `--bearer-token` | Add `Authorization: Bearer <token>` | — |
| `--api-key-header` / `--api-key-value` | Add a custom API key header | — |
| `--header` | Add any header, repeatable | — |

---

## 🎯 Hitting a specific API

The base URL used by generated tests is resolved in this order:

1. **`--base-url` flag** — always wins if passed
2. **`servers[0].url`** in your OpenAPI spec, if declared
3. Placeholder (`https://api.example.com`) if neither is set

```bash
python src/main.py --spec examples/your_api.yaml --out output/ \
  --base-url https://your-real-api.com
```

> 💡 `--base-url` only changes **where** requests go. **What** gets requested — the
> paths, params, and schemas — comes entirely from your spec's `paths` section. To
> test a real API meaningfully, write (or generate) a spec that actually describes
> its endpoints.

---

## 🔐 Auth headers

Bake auth straight into the generated tests — no manual editing needed:

```bash
# Bearer token
python src/main.py --spec examples/your_api.yaml --out output/ \
  --base-url https://your-real-api.com --bearer-token YOUR_TOKEN

# API key header
python src/main.py --spec examples/your_api.yaml --out output/ \
  --base-url https://your-real-api.com --api-key-header "X-API-Key" --api-key-value YOUR_KEY

# Any custom header(s), repeatable
python src/main.py --spec examples/your_api.yaml --out output/ \
  --base-url https://your-real-api.com --header "X-Env: staging" --header "X-Client-Id: 123"
```

These are injected automatically:
- **RestAssured** → set as the default `RestAssured.requestSpecification` in `setup()`
- **Playwright** → set as `extraHTTPHeaders` via `test.use()` at the top of the describe block

> ⚠️ **Don't commit generated files with real tokens baked in.** Export secrets as
> env vars and pass them as `--bearer-token "$TOKEN"` rather than typing them raw
> in a shared or logged terminal.

---

## 📄 Example output

Input: `examples/sample_openapi.yaml` — a small Pet Store-style API.

Output: `output/PetApiTest.java` — a compilable RestAssured class with methods like:

```java
@Test
void testGetPetById_Success() { ... }

@Test
void testGetPetById_NotFound() { ... }

@Test
void testCreatePet_MissingRequiredName() { ... }

@Test
void testCreatePet_NameExceedsMaxLength() { ... }
```

A real run typically produces 4–7 test cases per endpoint, spanning all four
coverage categories above.

---

## 📁 Project structure

```
ai-test-generator/
├── README.md
├── requirements.txt
├── .env.example
├── examples/
│   ├── sample_openapi.yaml         # demo Pet Store spec
│   └── rahul_places_api.yaml       # example: real-world practice API
├── output/                          # generated tests land here
└── src/
    ├── spec_parser.py               # OpenAPI → endpoint objects
    ├── test_generator.py            # builds the LLM prompt
    ├── gemini_client.py             # Gemini API (default, free)
    ├── claude_client.py             # Claude API (optional)
    ├── java_renderer.py             # → RestAssured (.java)
    ├── playwright_renderer.py       # → Playwright (.spec.ts)
    └── main.py                      # CLI entrypoint
```

---

## 🛠 Tech stack

- **Python 3.10+**
- **Gemini API** (`google-genai`) — default, free tier
- **Claude API** (`anthropic`) — optional
- **PyYAML** — OpenAPI parsing
- Output targets: **RestAssured** (Java) or **Playwright** (TypeScript)

---

## 🗺 Roadmap

- [ ] Feed real API responses back in to auto-correct generated assertions
- [ ] CI integration — flag new spec endpoints with no generated tests yet
- [ ] Support OAuth2/token-refresh auth flows, not just static headers
- [ ] `--framework cypress` output target

---

<div align="center">

Built as a demonstration of AI-assisted QA tooling — pairing LLM reasoning
with deterministic, structured code generation.

</div>
