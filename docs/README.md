# Documentation

## Manager / rota policy

Guides describe **allocation policy for any floor** — not a fixed list of named staff or residents. Demo names may appear in the app; this document stays role-based.

### View the manager guide (do not open `.pdf` inside Cursor)

Cursor shows PDF as raw code. Use:

```bash
open backend/docs/MANAGER_ROTA_GUIDE.html
```

Then **Print → Save as PDF** if you need a PDF. Or open the PDF in **Preview / Finder**.

### Regenerate manager PDF/HTML

```bash
cd backend && poetry run python scripts/generate_manager_pdf.py
```

| File | Purpose |
|------|---------|
| `MANAGER_ROTA_GUIDE.md` | Full narrative (edit this) |
| `MANAGER_ROTA_GUIDE.html` | Browser / print to PDF |
| `MANAGER_ROTA_GUIDE.pdf` | Share from Preview |
| `SHORTAGE_POLICY.md` | Technical shortage rules |

## Authentication

| File | Purpose |
|------|---------|
| [`AUTH_PROBLEM_STATEMENT.md`](./AUTH_PROBLEM_STATEMENT.md) | Why auth, who uses it, functional requirements (approved) |
| [`AUTH_IMPLEMENTATION_PLAN.md`](./AUTH_IMPLEMENTATION_PLAN.md) | Staff picker + PIN + JWT — build tasks |
