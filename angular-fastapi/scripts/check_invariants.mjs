#!/usr/bin/env node
/**
 * Comprueba invariantes entre el manifiesto, el pipeline y la versión publicada.
 *
 *   - `runner_tag` del deploy.yml debe coincidir con el tag del runner que usa
 *     el job de producción (`PROD_RUNNER_TAG`). Así el manifiesto no puede
 *     apuntar a un servidor distinto del que ejecuta el pipeline.
 *   - Si se pasa `--tag`, la versión de package.json debe coincidir con el tag
 *     `vX.Y.Z` que dispara producción.
 *
 * Uso:
 *   node deploy/scripts/check_invariants.mjs --file deploy.yml --runner-tag avancem-prod-apps
 *   node deploy/scripts/check_invariants.mjs --file deploy.yml --runner-tag ... --tag v1.4.0
 */

import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { validateManifestFile } from './lib/manifest.mjs';

const TAG_RE = /^v(\d+)\.(\d+)\.(\d+)$/;

/**
 * @param {{ runnerTag?: string, manifestRunnerTag: string, tag?: string, packageVersion?: string }} input
 * @returns {string[]} errores encontrados
 */
export function checkInvariants({ runnerTag, manifestRunnerTag, tag, packageVersion }) {
  const errors = [];
  if (!runnerTag) {
    errors.push('Falta el tag del runner de producción (PROD_RUNNER_TAG)');
  } else if (manifestRunnerTag !== runnerTag) {
    errors.push(
      `runner_tag del manifiesto (${manifestRunnerTag}) no coincide con el runner del job (${runnerTag})`,
    );
  }
  if (tag !== undefined) {
    const match = TAG_RE.exec(tag || '');
    if (!match) {
      errors.push(`Tag de producción inválido: ${tag || '(vacío)'}; se espera vX.Y.Z`);
    } else if (!packageVersion) {
      errors.push('No se pudo leer la versión de package.json');
    } else if (`v${packageVersion}` !== tag) {
      errors.push(`package.json (${packageVersion}) no coincide con el tag (${tag})`);
    }
  }
  return errors;
}

function usage() {
  return [
    'Uso: check_invariants.mjs --file deploy.yml --runner-tag <tag> [--tag vX.Y.Z] [--package-json frontend/package.json]',
    '',
    'Valida que el manifiesto, el runner del pipeline y package.json sean coherentes.',
  ].join('\n');
}

function parseArgs(argv) {
  const options = { file: '', runnerTag: '', tag: undefined, packageJson: 'package.json' };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === '--file') options.file = argv[++index] || '';
    else if (arg === '--runner-tag') options.runnerTag = argv[++index] || '';
    else if (arg === '--tag') options.tag = argv[++index] || '';
    else if (arg === '--package-json') options.packageJson = argv[++index] || 'package.json';
    else if (arg === '--help' || arg === '-h') options.help = true;
    else throw new Error(`Argumento no reconocido: ${arg}`);
  }
  return options;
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
    let packageVersion = '';
    try {
      packageVersion = JSON.parse(
        await readFile(resolve(process.env.APP_ROOT || process.cwd(), options.packageJson), 'utf8'),
      ).version || '';
    } catch {
      packageVersion = '';
    }
    const errors = checkInvariants({
      runnerTag: options.runnerTag,
      manifestRunnerTag: manifest.runnerTag,
      tag: options.tag,
      packageVersion,
    });
    if (errors.length > 0) {
      for (const error of errors) console.error(`ERROR: ${error}`);
      return 1;
    }
    console.log(JSON.stringify({ ok: true, runnerTag: manifest.runnerTag, version: packageVersion }));
    return 0;
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    return 1;
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  process.exitCode = await main();
}
