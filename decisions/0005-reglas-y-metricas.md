# 0005: Reglas de tránsito y métricas

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Quién decide:** equipo (según `sandbox_simulador_trafico.md`)

## Reglas
- **Rojo:** el arco solo descarga hacia movimientos en verde, ~1 veh / 2 s por pista.
- **Pare:** detención mínima de 2 s; cruza solo si el cruce tiene espacio.
- **Ceda el paso:** cruza si la calle prioritaria no tiene fila en ese instante.
- **Spillback:** si el arco siguiente está lleno, se espera aunque haya verde.

## Métricas
- **Vehículo especial:** `T_libre` = Σ largo / velocidad máxima; `T_real` = tiempo simulado; **demora = `T_real − T_libre`**; detenciones, espera por cruce y tramo más lento.
- **Por arco:** ocupación = autos en la fila / capacidad de almacenamiento (0–1), que es lo que alimenta el mapa de calor.
- **Tráfico de fondo:** viajes completados y pendientes, demora total y promedio, cola máxima por arco (lo que pide el track).

## Consecuencias
Orden de implementación si falta tiempo: rojo → spillback → pare → ceda el paso.
