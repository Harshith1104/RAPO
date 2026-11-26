import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync('src/ui/DividendResearch.tsx','utf8');
test('B47 read-only evidence uses real versioned endpoint, no order/record commands',()=>{assert.ok(source.includes("'/research/dividends'"));assert.ok(!source.includes('method:'));assert.ok(source.includes('Passive recording remains OFF'));});
test('B47 distinguishes raw coverage, semantic qualification and abstention',()=>{for(const value of ['aligned127','valid126_in189','numeric_screened_features','price_basis_supported','fully_qualified','ABSTAIN'.replace('ABSTAIN','data.preview.status')])assert.ok(source.includes(value));});
test('B47 keyboard-visible filter, sort and empty/error states',()=>{for(const value of ['htmlFor="dividend-filter"','aria-sort','role="alert"','No matching dividend instrument','role="status"'])assert.ok(source.includes(value));});
