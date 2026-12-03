import test from 'node:test';
import assert from 'node:assert/strict';
import { checkInvariants } from '../scripts/check_invariants.mjs';

test('acepta manifiesto y runner coincidentes', () => {
  assert.deepEqual(
    checkInvariants({ runnerTag: 'avancem-prod-apps', manifestRunnerTag: 'avancem-prod-apps', packageVersion: '0.3.0' }),
    [],
  );
});

test('bloquea un runner distinto o ausente', () => {
  assert.match(
    checkInvariants({ runnerTag: 'otro-runner', manifestRunnerTag: 'avancem-prod-apps' })[0],
    /no coincide/,
  );
  assert.match(checkInvariants({ runnerTag: '', manifestRunnerTag: 'unset-prod-runner' })[0], /Falta el tag/);
});

test('el tag de producción debe coincidir con package.json', () => {
  const base = { runnerTag: 'r', manifestRunnerTag: 'r' };
  assert.deepEqual(checkInvariants({ ...base, tag: 'v0.3.0', packageVersion: '0.3.0' }), []);
  assert.match(checkInvariants({ ...base, tag: 'v0.4.0', packageVersion: '0.3.0' })[0], /no coincide con el tag/);
  assert.match(checkInvariants({ ...base, tag: '0.3.0', packageVersion: '0.3.0' })[0], /Tag de producción inválido/);
  assert.match(checkInvariants({ ...base, tag: '', packageVersion: '0.3.0' })[0], /Tag de producción inválido/);
});
