#!/usr/bin/env node
/**
 * Valida el `deploy.yml` del proyecto y exporta variables para el pipeline.
 *
 * Uso:
 *   node deploy/scripts/validate_manifest.mjs --file deploy.yml
 *   node deploy/scripts/validate_manifest.mjs --file deploy.yml --json
 *   node deploy/scripts/validate_manifest.mjs --file deploy.yml --env-out manifest.env
 *
 * Sin dependencias externas: el parser solo admite el subconjunto documentado.
 */

import { writeFile } from 'node:fs/promises';
import { ManifestError, envLines, validateManifestFile } from './lib/manifest.mjs';

/** @param {string[]} argv */
function parseArgs(argv) {
  const options = { file: '', json: false, envOut: '' };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === '--file') options.file = argv[++index] || '';
    else if (arg === '--json') options.json = true;
    else if (arg === '--env-out') options.envOut = argv[++index] || '';
    else if (arg === '--help' || arg === '-h') options.help = true;
    else throw new ManifestError(`Argumento no reconocido: ${arg}`);
  }
  return options;
}

function usage() {
  return [
    'Uso: validate_manifest.mjs --file deploy.yml [--json] [--env-out manifest.env]',
    '',
    'Valida el manifiesto de despliegue y, opcionalmente, exporta las variables',
    'del pipeline en formato `export KEY=value`.',
  ].join('\n');
}

export async function main(argv = process.argv.slice(2)) {
  let options;
  try {
    options = parseArgs(argv);
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    return 2;
  }
  if (options.help) {
    console.log(usage());
    return 0;
  }
  if (!options.file) {
    console.error('ERROR: falta --file deploy.yml');
    return 2;
  }

  try {
    const manifest = await validateManifestFile(options.file);
    if (options.envOut) {
      await writeFile(options.envOut, envLines(manifest), { mode: 0o600 });
      console.log(`OK: ${options.envOut}`);
    }
    if (options.json || !options.envOut) {
      console.log(JSON.stringify(manifest, null, 2));
    }
    return 0;
  } catch (error) {
    const message = error instanceof ManifestError ? error.message : `Fallo inesperado: ${error.message}`;
    console.error(`ERROR: ${message}`);
    return 1;
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  process.exitCode = await main();
}
