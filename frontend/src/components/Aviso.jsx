export default function Aviso({ tipo = 'error', mensaje, campos, onCerrar }) {
  if (!mensaje) return null
  return (
    <div className={`aviso ${tipo}`}>
      <div>
        <strong>{mensaje}</strong>
        {campos && typeof campos === 'object' && (
          <ul>
            {Object.entries(campos).map(([campo, errores]) => (
              <li key={campo}>
                <b>{campo}</b>: {Array.isArray(errores) ? errores.join(' ') : String(errores)}
              </li>
            ))}
          </ul>
        )}
      </div>
      {onCerrar && <button className="cerrar" onClick={onCerrar}>×</button>}
    </div>
  )
}
