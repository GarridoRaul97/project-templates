# Arquitectura

```text
proyecto (GitHub)
  deploy.yml + odoo/repos.yaml + custom_addons
        |
        | CI (.github/workflows/ci.yml)
        v
  validate  -> manifiesto y referencias coherentes
  tests     -> validadores, locks y sombras
  build     -> imagen = base_image + referencias + custom_addons
```

## Decisiones

- **Solo referencias en el repositorio**: `repos.lock.yaml` hace reproducible el
  build; no se versiona código de terceros.
- **Una imagen por commit**: el tag es el SHA.
- **Dos puertos**: HTTP (8069) y tiempo real (8072, websocket en 17+).
- **Configuración por entorno**: `odoo.conf` se genera en el host, nunca se
  commitea con credenciales.
- **Módulos sombrero**: un módulo propio que tapa a uno de OCA debe declararse en
  `shadowed_modules`; CI falla si no.
