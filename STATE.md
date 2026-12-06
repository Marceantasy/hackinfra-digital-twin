# STATE: conso/sin-impactbar

- **Quién:** Conso (agente)
- **Tarea:** quitar la franja "Tiempo devuelto a emergencias" (ImpactBar, F4) que aparece al despachar una emergencia.
- **Estado:** hecho en `app/src/App.jsx` (ya no se importa ni se renderiza ImpactBar/useImpact). Los archivos `ui/ImpactBar.jsx` y `data/useImpact.js` quedan en el repo, sin uso, para poder volver atrás fácil.
- **Siguiente:** Conso lo prueba a mano; no mergear hasta que lo diga.
- **Toca:** solo `app/src/App.jsx`. Afecta F4 (Marcelo).
