import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const s=readFileSync('src/ui/QualificationResearch.tsx','utf8');
test('B48 is read-only evidence, not prediction activation or order submission',()=>{assert.ok(s.includes("'/research/qualification'"));assert.ok(!s.includes('method:'));assert.ok(s.includes('Passive recorder OFF'));});
test('B48 separates current cutoff, numeric availability and independent qualification',()=>{for(const v of ['current_completed','numerical_frozen_features','price_basis_compatible','identity_continuity','fully_qualified'])assert.ok(s.includes(v));});
test('B48 labelled filter, disclosures, error and empty-state recovery',()=>{for(const v of ['htmlFor="qualification-filter"','role="alert"','role="status"','No matching B4.8 instrument','<summary>'])assert.ok(s.includes(v));});
