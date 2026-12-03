/**
 * Parser y validador del `deploy.yml`.
 *
 * El manifiesto usa un subconjunto deliberadamente pequeño de YAML: claves
 * planas con valores escalares. Cualquier construcción fuera de ese contrato
 * (listas, mapas anidados, bloques, anclas) se rechaza en vez de interpretarse
 * a medias, para que un error de formato nunca produzca un despliegue distinto
 * del esperado.
 */

import { readFile } from 'node:fs/promises';

export class ManifestError extends Error {
  constructor(message) {
    super(message);
    this.name = 'ManifestError';
  }
}

const SLUG_RE = /^[a-z0-9][a-z0-9-]{1,40}$/;
const HOST_RE = /^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/;
const KEY_RE = /^[a-z][a-z0-9_]*$/;
const RESERVED_SLUGS = new Set(['www', 'api', 'admin', 'npm', 'mail', 'smtp']);

const KNOWN_KEYS = new Set([
  'project',
  'client',
  'domain',
  'fqdn',
  'production_fqdn',
  'runtime_port',
  'health_path',
  'db_image',
  'runner_tag',
]);

const DEFAULT_RUNNER_SENTINEL = 'unset-prod-runner';

/**
 * Extrae el comentario final de una línea sin tocar el contenido entre comillas.
 * @param {string} line
 */
function stripInlineComment(line) {
  let quote = '';
  for (let index = 0; index < line.length; index += 1) {
    const char = line[index];
    if (quote) {
      if (char === '\\' && quote === '"') {
        index += 1;
        continue;
      }
      if (char === quote) {
        if (quote === "'" && line[index + 1] === "'") {
          index += 1;
          continue;
        }
        quote = '';
      }
      continue;
    }
    if (char === '"' || char === "'") {
      quote = char;
      continue;
    }
    if (char === '#' && (index === 0 || /\s/.test(line[index - 1]))) {
      return line.slice(0, index);
    }
  }
  return line;
}

/**
 * Decodifica un escalar del manifiesto.
 * @param {string} raw
 * @param {number} lineNumber
 */
function parseScalar(raw, lineNumber) {
  const value = raw.trim();
  if (value === '') throw new ManifestError(`Línea ${lineNumber}: valor vacío`);
  if (/^[\[{&*!|>%@`-]/.test(value)) {
    throw new ManifestError(`Línea ${lineNumber}: estructura no admitida en el manifiesto: ${value}`);
  }
  let result;
  if (value.startsWith('"')) {
    if (!value.endsWith('"') || value.length < 2) {
      throw new ManifestError(`Línea ${lineNumber}: comillas dobles sin cerrar`);
    }
    try {
      result = JSON.parse(value);
    } catch {
      throw new ManifestError(`Línea ${lineNumber}: cadena entre comillas inválida`);
    }
  } else if (value.startsWith("'")) {
    if (!value.endsWith("'") || value.length < 2) {
      throw new ManifestError(`Línea ${lineNumber}: comillas simples sin cerrar`);
    }
    result = value.slice(1, -1).replaceAll("''", "'");
  } else {
    if (value.includes(': ')) {
      throw new ManifestError(`Línea ${lineNumber}: solo se admiten claves planas`);
    }
    result = value;
  }
  if (typeof result !== 'string' || /[\u0000-\u001f\u007f]/.test(result)) {
    throw new ManifestError(`Línea ${lineNumber}: valor con caracteres de control o no textual`);
  }
  return result;
}

/**
 * Convierte el texto del manifiesto en un objeto plano.
 * @param {string} text
 * @returns {Record<string, string>}
 */
export function parseFlatYaml(text) {
  if (typeof text !== 'string') throw new ManifestError('El manifiesto debe ser texto');
  /** @type {Record<string, string>} */
  const data = {};
  const lines = text.split(/\r?\n/);
  for (let index = 0; index < lines.length; index += 1) {
    const lineNumber = index + 1;
    const original = lines[index];
    if (original.includes('\t')) {
      throw new ManifestError(`Línea ${lineNumber}: no se admiten tabuladores`);
    }
    const trimmed = original.trim();
    if (trimmed === '' || trimmed.startsWith('#')) continue;
    if (/^\s/.test(original)) {
      throw new ManifestError(`Línea ${lineNumber}: no se admiten claves anidadas`);
    }
    const cleaned = stripInlineComment(original).trim();
    if (cleaned === '') continue;
    const separator = cleaned.indexOf(':');
    if (separator <= 0) throw new ManifestError(`Línea ${lineNumber}: falta 'clave: valor'`);
    const key = cleaned.slice(0, separator).trim();
    if (!KEY_RE.test(key)) throw new ManifestError(`Línea ${lineNumber}: clave inválida: ${key}`);
    if (Object.hasOwn(data, key)) throw new ManifestError(`Línea ${lineNumber}: clave duplicada: ${key}`);
    data[key] = parseScalar(cleaned.slice(separator + 1), lineNumber);
  }
  return data;
}

/**
 * @param {Record<string, string>} data
 * @param {string} key
 */
function requireString(data, key) {
  const value = data[key];
  if (typeof value !== 'string' || value.trim() === '') {
    throw new ManifestError(`Falta o es inválido: ${key}`);
  }
  return value.trim();
}

/**
 * @param {string} value
 * @param {string} field
 */
function requireHost(value, field) {
  const host = value.trim().toLowerCase().replace(/\.$/, '');
  if (!HOST_RE.test(host)) throw new ManifestError(`${field} no es un FQDN válido: ${value}`);
  return host;
}

/**
 * Valida el manifiesto y devuelve el contrato normalizado.
 * @param {Record<string, string>} data
 */
export function validateManifest(data) {
  for (const key of Object.keys(data)) {
    if (!KNOWN_KEYS.has(key)) throw new ManifestError(`Clave no admitida en el manifiesto: ${key}`);
  }

  const project = requireString(data, 'project').toLowerCase();
  if (!SLUG_RE.test(project) || project.includes('--') || RESERVED_SLUGS.has(project)) {
    throw new ManifestError(
      `Slug inválido: ${project}. Usa minúsculas, números y guiones; 2-41 caracteres y sin reservados.`,
    );
  }

  const domain = requireHost(requireString(data, 'domain'), 'domain');
  const fqdn = requireHost(requireString(data, 'fqdn'), 'fqdn');
  if (fqdn !== `${project}.${domain}`) {
    throw new ManifestError(`fqdn debe ser ${project}.${domain} para preproducción; recibido: ${fqdn}`);
  }

  const productionFqdn = data.production_fqdn
    ? requireHost(data.production_fqdn, 'production_fqdn')
    : '';
  if (productionFqdn && productionFqdn === fqdn) {
    throw new ManifestError('production_fqdn no puede coincidir con el FQDN de preproducción');
  }
  if (productionFqdn && !productionFqdn.startsWith(`${project}.`)) {
    throw new ManifestError(`production_fqdn debe empezar por ${project}. ; recibido: ${productionFqdn}`);
  }

  const port = Number(requireString(data, 'runtime_port'));
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new ManifestError(`runtime_port inválido: ${data.runtime_port}`);
  }

  const healthPath = requireString(data, 'health_path');
  if (!/^\/[A-Za-z0-9/_.-]*$/.test(healthPath)) {
    throw new ManifestError(`health_path inválido: ${healthPath}`);
  }

  const dbImage = requireString(data, 'db_image');
  if (!/^[a-z0-9][a-z0-9._/-]*:[A-Za-z0-9._-]+$/.test(dbImage) || /:latest$/.test(dbImage)) {
    throw new ManifestError(`db_image debe incluir imagen y tag de versión fijado: ${dbImage}`);
  }

  const runnerTag = (data.runner_tag || '').trim();
  if (runnerTag && !/^[A-Za-z0-9][A-Za-z0-9._-]{0,254}$/.test(runnerTag)) {
    throw new ManifestError(`runner_tag inválido: ${runnerTag}`);
  }

  return {
    project,
    client: (data.client || '').trim(),
    domain,
    fqdn,
    productionFqdn,
    runtimePort: port,
    healthPath,
    dbImage,
    runnerTag: runnerTag || DEFAULT_RUNNER_SENTINEL,
    runnerTagDeclared: Boolean(runnerTag),
  };
}

/**
 * Lee y valida un manifiesto desde disco.
 * @param {string} path
 */
export async function validateManifestFile(path) {
  let text;
  try {
    text = await readFile(path, 'utf8');
  } catch (error) {
    throw new ManifestError(`No se puede leer ${path}: ${error.code || error.message}`);
  }
  return validateManifest(parseFlatYaml(text));
}

/** @param {string} value */
export function shQuote(value) {
  return `'${String(value).replaceAll("'", `'\\''`)}'`;
}

/**
 * Exporta el manifiesto como variables de shell (formato `export KEY=value`).
 * @param {ReturnType<typeof validateManifest>} manifest
 */
export function envLines(manifest) {
  /** @type {Record<string, string | number>} */
  const mapping = {
    PROJECT_SLUG: manifest.project,
    PROJECT_CLIENT: manifest.client,
    PREPROD_DOMAIN: manifest.domain,
    PREPROD_FQDN: manifest.fqdn,
    PROD_FQDN: manifest.productionFqdn,
    APP_CONTAINER_PORT: manifest.runtimePort,
    HEALTH_PATH: manifest.healthPath,
    DB_IMAGE: manifest.dbImage,
    PROD_RUNNER_TAG: manifest.runnerTag,
  };
  return `${Object.entries(mapping)
    .map(([key, value]) => `export ${key}=${shQuote(value)}`)
    .join('\n')}\n`;
}

export { DEFAULT_RUNNER_SENTINEL };
