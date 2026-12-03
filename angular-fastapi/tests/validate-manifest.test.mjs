import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { ManifestError, envLines, parseFlatYaml, validateManifest } from '../scripts/lib/manifest.mjs';

const valid = `project: demo-shop
client: "Cliente, S.L."
domain: example.com
fqdn: demo-shop.example.com
production_fqdn: demo-shop.example.org
runtime_port: 8080
health_path: /api/health.json
db_image: "mariadb:11.4"
runner_tag: avancem-prod-apps
`;

test('parsea el subconjunto documentado y descarta comentarios', () => {
  const data = parseFlatYaml('# cabecera\n\nproject: demo-shop # slug\nclient: "Cliente, S.L."\ndb_image: \'mariadb:11.4\'\n');
  assert.deepEqual(data, { project: 'demo-shop', client: 'Cliente, S.L.', db_image: 'mariadb:11.4' });
});

test('rechaza listas, mapas anidados, anclas y bloques en lugar de interpretarlos', () => {
  for (const text of [
    'addons:\n  - uno\n',
    'project:\n  nombre: demo\n',
    'project: &anchor demo\n',
    'project: |\n  demo\n',
    'project: demo\n  extra: valor\n',
    'project: demo\ndomain: example.com\nproject: otro\n',
  ]) {
    assert.throws(() => parseFlatYaml(text), ManifestError);
  }
});

test('rechaza tabuladores, claves inválidas y valores vacíos', () => {
  for (const text of ['\tproject: demo\n', 'Project: demo\n', 'project:\n', 'project: "demo\n']) {
    assert.throws(() => parseFlatYaml(text), ManifestError);
  }
});

test('rechaza saltos de línea escapados y caracteres de control', () => {
  for (const text of ['project: "demo\\nshop"\n', 'client: "demo\\u0000shop"\n']) {
    assert.throws(() => parseFlatYaml(text), ManifestError);
  }
});

test('preproducción debe ser <project>.<domain> y el validador no corrige', () => {
  const bad = valid.replace('fqdn: demo-shop.example.com', 'fqdn: otro.example.com');
  assert.throws(() => validateManifest(parseFlatYaml(bad)), /fqdn debe ser/);
});

test('rechaza slugs reservados, con doble guion o demasiado cortos', () => {
  for (const slug of ['a', 'demo--shop', 'www', 'api', 'admin']) {
    const bad = valid.replace('project: demo-shop', `project: ${slug}`);
    assert.throws(() => validateManifest(parseFlatYaml(bad)), /Slug inválido/);
  }
});

test('exige un tag de versión fijado en la base de datos', () => {
  for (const image of ['mariadb', 'mariadb:latest']) {
    const bad = valid.replace('db_image: "mariadb:11.4"', `db_image: "${image}"`);
    assert.throws(() => validateManifest(parseFlatYaml(bad)), /imagen y tag de versión fijado/);
  }
});

test('un manifiesto sin runner_tag usa el centinela que bloquea producción', () => {
  const manifest = validateManifest(parseFlatYaml(valid.replace('runner_tag: avancem-prod-apps\n', '')));
  assert.equal(manifest.runnerTag, 'unset-prod-runner');
  assert.equal(manifest.runnerTagDeclared, false);
});

test('rechaza claves desconocidas y FQDN de producción coincidente', () => {
  assert.throws(() => validateManifest(parseFlatYaml(`${valid}secreto: valor\n`)), /Clave no admitida/);
  const same = valid.replace('production_fqdn: demo-shop.example.org', 'production_fqdn: demo-shop.example.com');
  assert.throws(() => validateManifest(parseFlatYaml(same)), /no puede coincidir/);
});

test('exporta variables de shell seguras y el centinela de producción', () => {
  const manifest = validateManifest(parseFlatYaml(valid.replace('client: "Cliente, S.L."', "client: \"Cliente d'Or, S.L.\"")));
  const lines = envLines(manifest);
  assert.match(lines, /export PROJECT_SLUG='demo-shop'/);
  assert.match(lines, /export PROD_RUNNER_TAG='avancem-prod-apps'/);
  assert.match(lines, /export PROJECT_CLIENT='Cliente d'\\''Or, S\.L\.'/);
  assert.match(lines, /export APP_CONTAINER_PORT='8080'/);
});
