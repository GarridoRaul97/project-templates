# Skill: revisar un cambio

- ¿El módulo declara dependencias que no están en `repos.yaml`?
- ¿Se ha tocado `addons/` o `enterprise/` (no permitido)?
- ¿Hay credenciales o rutas absolutas?
- ¿El `__manifest__.py` tiene la versión correcta?
- ¿El cambio rompe la instalación en limpio (`-i base` + módulos)?
- ¿Se ha actualizado la documentación del módulo?
