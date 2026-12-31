# HereAfter — Funeral preference discussion draft (staging)

Family workspace → Arrangements → Save preferences → Preference document.

The arrangement form is still the single source of truth. It adds optional embalming, viewing, burial or cremated remains, merchandise, and director-question fields. Existing arrangement fields remain supported. There is no schema migration.

## Review and create a copy

- Review the saved plan, then choose which sections to include.
- Care/disposition, service and merchandise are selected by default; preferred provider/decision-maker alias and questions are optional. Plan title and planning-for are always included. Review free-text fields and deselect sections containing information you do not intend to share.
- The document does not read family notes, account data, budget, legacy records or unrelated workspace content.
- Confirm that you reviewed the fictional draft, then use **Print / save as PDF**. The browser print dialog offers PDF saving on supported systems. The print stylesheet hides workspace navigation and controls.
- Changing the selection requires reviewing again before the print button is enabled.
- Nothing is sent to a funeral home. This is not a contract, service authorization, legal appointment of a decision-maker, order, or price quote. No legal compliance determination is made.
- Portal submission with purpose-specific consent, identity verification, audit events, expiring access, revocation and secure storage remains future work. A downloaded PDF cannot be revoked by HereAfter.

Use fictional data only; the staging restriction and existing backend remain unchanged. No deployment or database cutover is included.

## Test

```
node tests/test_render.cjs
node tests/test_preferences.cjs
python tests/test_api.py
```

Browser acceptance: sign in with a fictional account, save an arrangement, reload, open Preference document, toggle sections, review the generated preview, confirm and print/save PDF. Verify unrelated notes and unselected optional sections do not appear. Repeat on mobile, and test that the document does not appear in the professional workspace.
