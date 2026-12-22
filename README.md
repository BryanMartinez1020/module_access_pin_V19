# Acceso por PIN a aplicaciones de Odoo 19

Este módulo permite que varios empleados compartan una cuenta de Odoo 19
Enterprise y usen un PIN individual para abrir las aplicaciones autorizadas.

## Acceso por aplicación

| Aplicación | Credencial requerida |
| --- | --- |
| Contactos y Punto de Venta, incluidos sus submenús | Acceso libre, incluso con una regla de PIN activa |
| Ajustes y Aplicaciones | Contraseña maestra una vez configurada |
| Inventario y demás aplicaciones con reglas de empleado | PIN de un empleado autorizado o contraseña maestra |
| Aplicaciones nuevas sin reglas de empleado | Contraseña maestra |

## Requisitos

- Odoo 19 Enterprise con los módulos `base`, `web`, `web_enterprise` y `hr`.
- El paquete Python `cryptography` en el entorno donde se ejecuta Odoo.
- Acceso de administrador para instalar el módulo y configurar las restricciones.

## Instalación

1. Clone el repositorio dentro de un directorio incluido en `addons_path` de Odoo. Mantenga el nombre de carpeta `module_access_pin_V19`.

   ```bash
   git clone https://github.com/BryanMartinez1020/module_access_pin_V19.git
   ```

2. Reinicie Odoo, active el modo desarrollador y seleccione **Aplicaciones → Actualizar lista de aplicaciones**.
3. Quite el filtro **Aplicaciones**, busque `module_access_pin_V19` e instálelo.

## Actualización desde V18

Instale `module_access_pin_V19` antes de desinstalar `module_access_pin_V18`.
Durante la instalación se adoptan los identificadores externos existentes para
reutilizar reglas, vistas y acciones. Después desinstale V18 y reinicie Odoo;
la contraseña maestra y sus parámetros se conservan durante ese paso.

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
./odoo-bin -d <base_de_pruebas> -i module_access_pin_V19 --test-enable --test-tags /module_access_pin_V19 --stop-after-init
```

Desde la raíz del repositorio, ejecute las pruebas del servicio web con Node.js.

```bash
node tests/application_access_service.test.cjs
```

## Licencia

LGPL-3, según el manifiesto del módulo.
