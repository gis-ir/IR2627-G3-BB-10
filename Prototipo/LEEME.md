# Prototipo funcional de SIGESN

Prototipo de la interfaz de usuario de SIGESN (Sistema Integral de Gestión para ESN Sevilla), hecho para el proyecto de Ingeniería de Requisitos 2026-27 del grupo IR-G3-BB-10.

Autores del prototipo: Simone Sanasi, Pedro Pérez González, Ricardo Lissen Lopez, Luis Miguel Camacho Chura.

## Cómo abrirlo

Basta con abrir `SIGESN_prototipo.html` con doble clic en cualquier navegador (Chrome, Firefox, Safari o Edge). No hace falta instalar nada ni tener conexión: es un único archivo HTML con todo el código dentro.

Los datos son ficticios y se guardan en el propio navegador (localStorage) después de cada operación, así que todo lo que se haga se conserva al cerrar el navegador y volver a abrirlo: cuentas nuevas, inscripciones, actividades, buddies, facturas, solicitudes de patrocinio, etc. Hay que tener en cuenta que:

- los datos quedan en ese navegador y en ese ordenador; con otro navegador u otro ordenador se empieza con los datos de ejemplo;
- en modo incógnito o borrando los datos de navegación se pierden.

## Cuentas de prueba

Todas tienen la contraseña `demo1234`.

| Cuenta | Rol |
| --- | --- |
| anna@demo.es | Estudiante internacional con ESNCard |
| tomas@demo.es | Estudiante internacional sin ESNCard |
| lucia@demo.es | Coordinadora de actividades |
| pablo@demo.es | Tesorero |
| marta@demo.es | Gestora de patrocinios |
| daniel@demo.es | Social media manager |

## Panel de demostración

El botón «⚙ Demo» de la esquina inferior izquierda permite:

- cambiar de rol sin escribir la contraseña;
- activar «Mostrar trazabilidad», que muestra junto a cada elemento el código del caso de uso, requisito, regla de negocio o clase de la ERS y el DAS que implementa;
- descargar una copia de seguridad de los datos en JSON y restaurarla, por ejemplo para pasarlos a otro ordenador;
- volver a los datos de ejemplo (pide confirmación, porque borra todos los cambios).

## Qué cubre

Todos los casos de uso especificados en la ERS (CU-001 a CU-011), con sus reglas de negocio:

- zona pública: catálogo de actividades, directorio de partners, formulario para hacerse partner y asistente virtual Neso, en español e inglés;
- estudiante: inscripción y pago en la pasarela externa, ESNCard, cancelación con o sin reembolso, valoraciones y notificaciones (incluido el recordatorio 24 horas antes de cada actividad);
- coordinador de actividades: panel con indicadores, creación y cancelación de actividades, inscritos, asistencia, valoraciones y buddy system;
- tesorero: subida de facturas, revisión de los datos extraídos por la IA y registro contable;
- gestor de patrocinios: aprobación, rechazo y subsanación de solicitudes y activación de partners;
- social media manager: dashboard de redes sociales y programación de publicaciones;
- todos los voluntarios: bandeja de soporte, incidencias y registro de operaciones.

Las capturas del apartado 5 del DAS (Interfaz de usuario) están hechas con este prototipo.

## Pruebas

La carpeta `pruebas` contiene dos comprobaciones automáticas:

- `e2e_prototipo.py` recorre en un navegador real los flujos de todos los roles (92 comprobaciones): reglas de negocio, mensajes de error, persistencia de los datos al cerrar el navegador y adaptación a distintos tamaños de pantalla. Necesita Playwright:

  ```
  python3 -m pip install playwright
  python3 -m playwright install chromium
  python3 pruebas/e2e_prototipo.py
  ```

- `comprobar_codigos.py` comprueba que todos los códigos que muestra «Mostrar trazabilidad» existen en el proyecto Proteus. Se ejecuta desde la raíz del repositorio:

  ```
  python3 Prototipo/pruebas/comprobar_codigos.py
  ```

## Video tutorial

A continuación, dejamos un enlace a un video tutorial en el que se explican y se muestran las distintas partes del prototipo, y su funcionamiento:

https://drive.google.com/file/d/11zdkg25Uk0i2l1A1bnUG_ueTxBiALhHz/view?usp=sharing