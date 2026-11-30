# Roadmap de trabajo (bloque por bloque)

Convención: cada bloque tiene un entregable verificable y una prueba de salida. No se empieza el siguiente hasta que el anterior esté en verde. Las estimaciones son de trabajo parcial, no de jornada completa.

## Mapa rápido

| Bloque | Nombre | Duración | Depende de |
|---|---|---|---|
| B0 | Definición del sistema | Hecho | Ninguno |
| B1 | Repositorio y entorno Django | 1 día | B0 |
| B2 | Modelos, migraciones y admin | 2-3 días | B1 |
| B3 | Capa de dominio (POO) | 3-4 días | B2 |
| B4 | Reserva, confirmación y cancelación | 1 semana | B3 |
| B5 | Web del cliente y agenda | 1 semana | B4 |
| B6 | Multi-local y planes | 1 semana | B5 |
| B7 | Recordatorios, CI y deploy | 1 semana | B6 |
| B8 | Venta, métricas y portafolio | 1-2 semanas | B7 |
| B9 | App Android (futuro, último) | 3-4 semanas | B7 y B8 |

Regla de oro: todo lo que el usuario hace pasa por `domain/servicios.py`. Así, cuando llegue B9, la app móvil solo consume la misma lógica y no se reescriben las reglas.

## B0 — Definición del sistema (hecho)

**Objetivo:** poder explicar el producto en 5 minutos sin improvisar.
**Entregable:** casos de uso, modelo de datos, diseño POO, stack y decisiones.
**Prueba de salida:** documentación revisada en `docs/01` a `docs/04`.

## B1 — Repositorio y entorno Django

**Objetivo:** proyecto Django que arranque limpio, con dependencias fijadas y repo en GitHub.
**Tareas:**
- [x] `git init` y repo `NachoUrbanoBJJ/reservas-saas` con `.gitignore` (venv, `.env`, `db.sqlite3`, `__pycache__`).
- [x] Entorno virtual con Python 3.14 y Django 6.1.x fijado en `requirements.txt`.
- [x] `requirements-dev.txt` con pytest, pytest-django y Playwright.
- [x] Proyecto `config/` con `settings.py` leyendo `DEBUG` y `SECRET_KEY` desde variables de entorno.
- [x] `README.md` con instrucciones de instalación y arranque.
- [x] Esqueleto de GitHub Actions que corra `manage.py check` y pytest.
**Prueba de salida:** `python manage.py check` sin errores y CI en verde con el repo vacío.

## B2 — Modelos, migraciones y admin

**Objetivo:** persistir el modelo de datos definido y poder cargar un local desde el admin.
**Tareas:**
- [x] Apps `locales`, `reservas` y `usuarios`.
- [x] Modelos: `Plan`, `Tenant`, `Perfil`, `Servicio`, `Profesional`, `HorarioSemanal`, `ExcepcionHorario`, `Turno`, `ListaEspera`, `Notificacion`, `EventoAuditoria`.
- [x] `BigAutoField` por defecto, índices y la restricción unique de `Turno` que impide dobles turnos.
- [x] Migración inicial aplicada sin errores.
- [x] Admin con alta y edición de local, plan, servicio, profesional y horario.
- [x] Datos semilla: planes `Gratis` y `Pro` (management command `inicializar_planes`).
**Prueba de salida:** desde el admin se crea un local con servicio y profesional, y el shell muestra los planes cargados.

## B3 — Capa de dominio (POO)

**Objetivo:** que las reglas de negocio existan sin depender de Django ni de la base de datos.
**Tareas:**
- [x] `domain/value_objects.py`: `RangoHorario`, `Dinero`, `SolicitudTurno`, `Aviso`.
- [x] `domain/reglas.py`: reglas de horario, excepciones, solape, antelación y cupo del plan con Strategy y cadena de validación.
- [x] `domain/estados.py`: `EstadoTurno` y transiciones permitidas.
- [x] `domain/notificadores.py`: consola, email y compuesto.
- [x] `domain/excepciones.py` y `domain/servicios.py` con `ServicioReservas`.
- [x] Tests unitarios sin base de datos, objetivo mayor al 85% de cobertura en `domain/`.
**Prueba de salida:** `pytest tests/unit` en verde sin crear la base de datos.

## B4 — Reserva, confirmación y cancelación

**Objetivo:** los tres flujos críticos (CU-04, CU-05 y CU-06) funcionando de punta a punta.
**Tareas:**
- [x] `repositorio` que traduzca entre el dominio y el ORM, con `select_for_update` y transacción atómica.
- [x] Reserva que valide horario, feriado, solape y límite del plan antes de persistir.
- [x] Confirmación y cancelación pasando por la máquina de estados.
- [x] Registro de `EventoAuditoria` en cada cambio.
- [x] Intento de notificación con registro en `Notificacion`; un fallo no revierte el turno.
- [x] Tests de integración: solape rechazado, cancelación fuera de plazo y aislamiento de errores de email.
- [x] Comandos de demostración: `preparar_demo`, `crear_turno_demo`, `confirmar_turno` y `cancelar_turno`.
**Prueba de salida:** dos reservas simultáneas sobre el mismo slot dejan exactamente una fila activa.

## B5 — Web del cliente y agenda

**Objetivo:** que un cliente reserve sin llamar ni escribir por WhatsApp.
**Tareas:**
- [x] Landing del local en `/<slug>/` con servicios y profesionales activos.
- [x] Ficha pública del local: foto, nombre, descripción de lo que hace, calendario y turnos disponibles.
- [x] Formulario de reserva con selector de horarios en JS vanilla.
- [x] Agenda del día para recepcionista, filtrable por profesional y estado, con login por rol.
- [ ] Vista semanal de la agenda.
- [ ] Check-in (CU-09) con búsqueda por apellido; QR queda opcional.
- [ ] Reporte de ocupación a CSV (CU-12).
- [ ] CSS propio sobrio, responsive y probado a 320, 375 y 1280 px.
- [ ] Playwright E2E: reservar, confirmar y cancelar desde el navegador.
**Prueba de salida:** una reserva hecha desde la web aparece en la agenda y el CSV refleja el estado final.

## B6 — Multi-local y planes

**Objetivo:** un solo deploy atiende varios locales sin que se vean entre sí.
**Tareas:**
- [ ] `TenantMiddleware` que lea el slug y fije el tenant activo con `contextvars`.
- [ ] `PorTenantManager` para filtrar automáticamente cada consulta.
- [ ] Alta de local (CU-01) y cambio de plan (CU-11) desde el admin.
- [ ] Límites de profesionales y turnos por mes según `Plan`.
- [ ] Lista de espera (CU-07) y liberación automática al cancelar.
- [ ] Test de aislamiento A/B: un turno del local A devuelve 404 para el usuario del local B.
**Prueba de salida:** dos locales distintos funcionan en la misma instancia y el test de aislamiento pasa.

## B7 — Recordatorios, CI y deploy

**Objetivo:** dejar el sistema accesible por HTTPS y con tareas automáticas.
**Tareas:**
- [ ] Management command `enviar_recordatorios` (CU-10) y scheduled task en PythonAnywhere.
- [ ] Configuración de producción: `DEBUG=False`, variable `SECRET_KEY`, SMTP y `ALLOWED_HOSTS`.
- [ ] GitHub Actions completa con tests unitarios, integración y E2E.
- [ ] Deploy WSGI en PythonAnywhere con HTTPS.
- [ ] Landing estática en GitHub Pages que linke al demo y al directorio de clientes.
**Prueba de salida:** el demo público responde HTTPS y el recordatorio se registra sin intervención manual.

## B8 — Venta, métricas y portafolio

**Objetivo:** convertir el sistema en evidencia comercial.
**Tareas:**
- [ ] Elegir 1 o 2 locales reales (academia de BJJ o estudio cercano) e instalarlo gratis un mes a cambio de testimonio y capturas.
- [ ] Definir mensaje de venta y precios: Gratis (1 profesional, 30 turnos) / Pro (5 profesionales, 500 turnos, recordatorios y reportes).
- [ ] Medir una métrica simple: turnos ahorrados, dobles turnos evitados u horas de planilla eliminadas.
- [ ] Publicar como cuarto proyecto full stack en el portafolio, con captura, problema, solución y link al demo.
- [ ] Directorio de clientes en la landing: foto, nombre e info de cada local, con link a su ficha `/<slug>/`.
- [ ] Usar repo y demo como evidencia en propuestas de Workana de Django y POO.
**Prueba de salida:** al menos un local real usándolo y una captura o testimonio publicado.

## B9 — App Android (futuro, último bloque)

**Objetivo:** permitir reservar y consultar la agenda desde un celular sin reescribir la lógica de negocio.

**Por qué va al final:** agregar una app antes de tener clientes y API estable es trabajo perdido. Primero se valida el negocio en la web (B8); recién después se paga el costo de la app.

**Tareas:**
- [ ] Exponer las operaciones de `ServicioReservas` como API REST con Django REST Framework, versionada en `/api/v1/` y documentada con OpenAPI.
- [ ] Autenticación con tokens y permisos por rol y tenant; el middleware de tenant también aplica a la API.
- [ ] Hacer que el frontend web consuma la misma API, para que web y móvil compartan contrato.
- [ ] Sincronización offline básica: cola local de reservas y resolución de conflictos contra el servidor.
- [ ] Notificaciones push con Firebase Cloud Messaging reutilizando el registro `Notificacion`.
- [ ] App con Expo y React Native (o Kotlin nativo si se quiere potenciar el aprendizaje): primera versión solo reservar, confirmar y ver agenda.
- [ ] Pruebas en dispositivo real y publicación en Play Store con cuenta de desarrollador.
**Prueba de salida:** una reserva creada desde el celular aparece en la web con el mismo tenant y las mismas reglas de dominio.

**Decisión a tomar cuando llegue el momento:** Expo/React Native reutiliza más código y es más rápido; Kotlin nativo enseña más Android puro pero duplica trabajo. Se elige según el tiempo disponible en ese momento.

## Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Quedarse armando el admin y nunca llegar a la reserva | B3 y B4 son la prioridad: ahí está el valor y la POO |
| Que el cliente no use el sistema | Instalarlo vos y capacitar en persona durante la primera semana |
| Dobles turnos por concurrencia | Restricción unique en base de datos y `select_for_update` en el servicio |
| PythonAnywhere con poco CPU | El job de recordatorios corre una vez por día, no en cada request |
| Scope creep (QR, WhatsApp, pagos, Android) | Todo eso queda en B9 o después; no se toca sin un cliente real |
| Android convertido en excusa para no vender | B9 depende explícitamente de B8: sin un local real usando el sistema, no se inicia |
