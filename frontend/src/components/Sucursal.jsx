import { useEffect, useState } from 'react'
import { solicitar } from '../api'
import Aviso from './Aviso'

export default function Sucursal({ puedeEditar }) {
  const [solicitudes, setSolicitudes] = useState([])
  const [critico, setCritico] = useState(null)
  const [error, setError] = useState(null)
  const [exito, setExito] = useState('')
  const [despachando, setDespachando] = useState(null)
  const [estadosMp, setEstadosMp] = useState(null)

  async function cargar() {
    setError(null)
    solicitar('/solicitudes-sucursal/').then(setSolicitudes).catch(setError)
    solicitar('/sucursal/solicitudes/')
      .then((r) => setEstadosMp(Object.fromEntries((r.solicitudes || r || []).map((x) => [x.codigo, x.estado]))))
      .catch(() => setEstadosMp(null))
    try {
      setCritico(await solicitar('/sucursal/stock-critico/'))
    } catch (e) {
      setCritico(null)
      setError(e)
    }
  }

  useEffect(() => { cargar() }, [])

  async function despachar(s) {
    const transportista = window.prompt(`Transportista para ${s.codigo}`, 'Transporte Music Pro')
    if (transportista === null) return
    setDespachando(s.id)
    try {
      const r = await solicitar(`/solicitudes-sucursal/${s.id}/despachar/`, {
        method: 'POST',
        body: { transportista },
      })
      setExito(`${r.codigo} despachada (${r.numero_despacho}). MP Shop respondió: ${r.respuesta_sucursal?.mensaje || 'OK'}`)
      cargar()
    } catch (e) {
      setError(e)
    } finally {
      setDespachando(null)
    }
  }

  const productos = critico?.productos || []

  return (
    <section>
      <Aviso mensaje={error?.message} campos={error?.campos} onCerrar={() => setError(null)} />
      <Aviso tipo="exito" mensaje={exito} onCerrar={() => setExito('')} />

      <div className="tarjeta">
        <div className="cabecera">
          <h2>Solicitudes recibidas desde MP Shop</h2>
          <button className="secundario" onClick={cargar}>Actualizar</button>
        </div>
        <table>
          <thead>
            <tr><th>Código</th><th>Ref. sucursal</th><th>Sucursal</th><th>Productos</th><th>Estado en Bodega</th><th>Estado en MP Shop</th><th>Despacho</th><th></th></tr>
          </thead>
          <tbody>
            {solicitudes.map((s) => (
              <tr key={s.id}>
                <td>{s.codigo}</td>
                <td>{s.referencia_sucursal}</td>
                <td>{s.sucursal}</td>
                <td>{s.items.map((i) => `${i.cantidad} × ${i.sku}`).join(', ')}</td>
                <td><span className={`estado ${s.estado.toLowerCase()}`}>{s.estado}</span></td>
                <td>
                  {estadosMp && estadosMp[s.referencia_sucursal]
                    ? <span className={`estado ${estadosMp[s.referencia_sucursal].toLowerCase()}`}>{estadosMp[s.referencia_sucursal]}</span>
                    : '—'}
                </td>
                <td>{s.numero_despacho ? `${s.numero_despacho}${s.transportista ? ` · ${s.transportista}` : ''}` : '—'}</td>
                <td>
                  <div className="botones">
                  {puedeEditar && (s.estado === 'PENDIENTE' || s.estado === 'APROBADA') && (
                    <button className="mini" disabled={despachando === s.id} onClick={() => despachar(s)}>
                      {despachando === s.id ? 'Enviando…' : 'Despachar'}
                    </button>
                  )}
                  </div>
                </td>
              </tr>
            ))}
            {solicitudes.length === 0 && (
              <tr><td colSpan="8" className="centro">Aún no hay solicitudes. MP Shop las crea desde su pantalla de Abastecimiento.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="tarjeta">
        <h2>Stock crítico en la sucursal (dato de MP Shop)</h2>
        {critico ? (
          <>
            <p className="nota">Umbral: {critico.umbral} unidades · {critico.total} producto(s) bajo el umbral.</p>
            <table>
              <thead>
                <tr><th>SKU</th><th>Producto</th><th>Sucursal</th><th>Stock tienda</th><th>Sugerido</th><th>Stock Bodega</th><th>¿Alcanza?</th></tr>
              </thead>
              <tbody>
                {productos.map((p) => (
                  <tr key={`${p.sucursal_id}-${p.sku}`}>
                    <td>{p.sku}</td>
                    <td>{p.nombre}</td>
                    <td>{p.sucursal}</td>
                    <td>{p.stock}</td>
                    <td>{p.cantidad_sugerida}</td>
                    <td>{p.stock_bodega ?? 'No existe en Bodega'}</td>
                    <td>
                      <span className={`estado ${p.podemos_abastecer ? 'enviado' : 'error'}`}>
                        {p.podemos_abastecer ? 'SÍ' : 'NO'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        ) : (
          <p className="nota">Sin datos de MP Shop.</p>
        )}
      </div>
    </section>
  )
}
