# Acceso por PIN a aplicaciones de Odoo 18

Contactos y Punto de Venta se abren sin PIN, incluidos sus submenús y aunque
tengan una regla de PIN activa. Inventario y las demás aplicaciones protegidas
del cliente web solicitan PIN o contraseña maestra.
No se modifica código nativo ni se crean reglas automáticas sobre sus modelos.

## Requisitos

- Odoo 18 Enterprise con los módulos `base`, `web`, `web_enterprise` y `hr`.
- El paquete Python `cryptography` en el entorno donde se ejecuta Odoo.
- Acceso de administrador para instalar el módulo y configurar las restricciones.

## Instalación

1. Clone el repositorio dentro de un directorio incluido en `addons_path` de Odoo. Mantenga el nombre de carpeta `module_access_pin_V18`.

   ```bash
   git clone https://github.com/BryanMartinez1020/module_access_pin_V18.git
   ```

2. Reinicie Odoo, active el modo desarrollador y seleccione **Aplicaciones → Actualizar lista de aplicaciones**.
3. Quite el filtro **Aplicaciones**, busque `module_access_pin_V18` e instálelo.

## Configuración

1. Abra Ajustes → Restricción PIN y registre una contraseña maestra.
   Sin contraseña maestra, Ajustes permite la configuración inicial.
2. En **Administrar restricciones**, cree una regla por aplicación y empleado, con su PIN individual.
   Los empleados no necesitan un usuario propio de Odoo.
3. Al abrir una aplicación protegida, seleccione al empleado e ingrese su PIN.
   La contraseña maestra abre cualquier aplicación sin seleccionar empleado.
4. Ajustes y Aplicaciones solo aceptan la contraseña maestra.

Las aplicaciones nuevas quedan cubiertas automáticamente; sin una regla de
empleado solo se permite la contraseña maestra. Los PIN vacíos y las reglas o
empleados archivados no conceden acceso. Volver a seleccionar la aplicación
raíz solicita nuevamente el PIN; navegar por sus submenús conserva el acceso.

## Alcance

Esta funcionalidad controla la entrada a las aplicaciones del cliente web
(menús, acciones asociadas y rutas de aplicaciones). No sustituye las ACL ni
las reglas de registros de Odoo, y no constituye un aislamiento de datos frente
a llamadas RPC directas hechas con la cuenta compartida. Odoo registra las
operaciones bajo el usuario compartido; este módulo no cambia esa auditoría.

## Desinstalación

Odoo elimina los modelos, vistas y assets del módulo. El hook elimina únicamente
los parámetros `module_access_pin.*`. No cambia los permisos de los módulos
nativos. Recargue las pestañas abiertas después de desinstalar.

## Verificación

Para ejecutar las pruebas del módulo, use una base de datos de pruebas al instalarlo mediante `odoo-bin`.

```bash
./odoo-bin -d <base_de_pruebas> -i module_access_pin_V18 --test-enable --test-tags /module_access_pin_V18 --stop-after-init
```

Desde la raíz del repositorio, ejecute las pruebas del servicio web con Node.js.

```bash
node tests/application_access_service.test.cjs
```

## Licencia

LGPL-3, según el manifiesto del módulo.
