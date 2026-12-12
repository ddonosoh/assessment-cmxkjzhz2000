# Notas: reclamos de recordatorios, Colegios Cordillera Azul

## Reclamos

1. **Paula Muñoz:** el pago automático se le descontó el martes, y el viernes le llegó un recordatorio de pago.
2. **Rodrigo Soto:** no había pagado y tiene 3 hijos. Recibió 3 correos iguales el mismo día, uno por cada hijo. La directora de finanzas pidió que a cada apoderado le llegue un solo correo.

El servicio corre una vez al día, así que los correos repetidos no salían de varias ejecuciones. Salían de una sola ejecución que generaba un recordatorio por cada cuota.

## Causas encontradas

La decisión de enviar o no un recordatorio se toma en la tabla `cuotas`, en `app/recordatorios.py`, según su `estado` y su `vencimiento`.

- **Paula:** la consulta filtraba con `estado != 'pagada'`. Cuando se lanza un cargo automático, la cuota queda `en_proceso` hasta que el banco lo confirma, y ese estado se recordaba igual que `pendiente`. Por el mismo motivo, las cuotas `anulada` también recibían recordatorio.
- **Rodrigo:** cada fila de la consulta es una cuota, y se devolvía un recordatorio por fila. El id del apoderado no se usaba para agrupar.

## Decisiones y por qué

### 1. Cargos automáticos en proceso
- Solo se recuerdan los estados `pendiente` y `en_proceso`, con la condición `estado IN (...)`. Las cuotas `anulada` quedan fuera, y un estado nuevo tampoco se recuerda hasta que alguien lo decida.
- Una cuota `en_proceso` **no** se recuerda, salvo que lleve **más de 3 días hábiles** sin confirmarse. En ese caso se vuelve a avisar, porque probablemente el cargo quedó trabado.
- Los días hábiles se cuentan con `app/calendario.py`, que incluye los feriados de Chile y es el mismo que usa `rebotes.py`. El cálculo se hace en Python y no en SQL, para que funcione igual en SQLite y en PostgreSQL.
- Con esta regla, en el caso de Paula (martes a viernes, 3 días hábiles) el recordatorio ya no se envía.

### 2. Un correo por apoderado y colegio
- Cada recordatorio agrupa todas las cuotas de un apoderado **en un colegio**, usando `(apoderado_id, colegio_id)` como clave.
- **Por qué no uno por apoderado para toda la red:** cada colegio es una cuenta Toku distinta, con su propio remitente y su propio link de pago. Un solo correo con cuotas de varios colegios necesitaría un remitente de la red, que hoy no existe, y varios links de pago en el mismo correo.
- **Resultado:** cualquier apoderado con hijos en un solo colegio recibe un único correo. Rodrigo, que tiene hijos en La Florida y en Ñuñoa, pasa de 3 correos a 2. Jorge Pino, con 2 hijos en Maipú, pasa de 2 a 1.
- Si un mismo correo tiene cuotas vencidas y por vencer, se marca como `vencida`, porque es lo más urgente.
- La agrupación se hace en Python, después de la consulta. Así se evitan funciones de SQL que son distintas en SQLite y en PostgreSQL.

### Cambio en la respuesta de `GET /recordatorios`
Antes había una entrada por cuota. Ahora hay una entrada por apoderado y colegio, con estos campos: `apoderado_id`, `apoderado`, `email`, `colegio`, `remitente`, `link_pago`, `tipo` y `cuotas`. La lista `cuotas` incluye, por cada cuota, `cuota_id`, `alumno`, `periodo`, `monto_clp`, `vencimiento` y `tipo`. **El servicio que envía los correos tiene que adaptarse a esta forma.**

## Cómo lo probé

`pytest` corre 14 tests y pasan todos. Los tests de recordatorios están en `tests/recordatorios/` y usan los datos de demo.

- `test_base.py`: una cuota vencida se recuerda; las cuotas pagadas y anuladas no.
- `test_revision_cargos_automaticos.py`: Paula con 2 días hábiles en proceso no recibe recordatorio; con 3 (el límite) tampoco; con 4 sí. Luis Vidal, cuya cuota está pendiente después de un cargo rechazado, sigue recibiendo recordatorio.
- `test_consistencia_por_apoderado.py`: no hay recordatorios repetidos por apoderado y colegio. Los hermanos Pino reciben 1. Rodrigo recibe 2, cada uno con su link. Un correo con cuotas vencidas y por vencer queda como `vencida`.

## Pendiente

- **Directora y Camila:** confirmar que un correo por colegio cumple con lo pedido. La recomendación y su argumento están en la sección 2.
- **Ignacio:** coordinar el cambio de forma de la respuesta con el servicio que envía los correos, antes de publicar.
- **Valentina:** confirmar cuánto tarda de verdad la confirmación del banco. Los 3 días hábiles son un supuesto.
- **Cargo trabado:** cuando una cuota lleva más de 3 días hábiles en proceso, solo se vuelve a recordar al apoderado. Convendría además crear una alerta para Operaciones (`alertas_operaciones`).
- **`motivo_rechazo`:** no se usa. Un cargo rechazado recibe el mismo recordatorio que cualquier cuota pendiente.
- **Feriados:** `calendario.py` solo tiene los de 2026. Un cargo en proceso que cruce a 2027 contaría mal los días hábiles.
