import { readFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
const hash = p => createHash('sha256').update(readFileSync(p)).digest('hex');
const p = JSON.parse(readFileSync('public/provenance.json'));
if (hash('public/evidence.json') !== p.outputSha256) throw Error('Prepared evidence hash mismatch');
if (readdirSync('public').sort().join(',') !== 'NOTICE.txt,evidence.json,provenance.json') throw Error('Unexpected public asset');
console.log('PASS prepared evidence and public asset allowlist');
