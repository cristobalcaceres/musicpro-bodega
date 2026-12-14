import { useEffect, useState } from 'react'
import { formatoCLP, productosApi, solicitar } from '../api'
import Aviso from './Aviso'

const VACIO = { sku: '', nombre: '', categoria: '', proveedor: '', descripcion: '', precio: '', stock: '', stock_minimo: '5' }

export default function Productos({ puedeEditar }) {
  const [productos, setProductos] = useState([])
  const [busqueda, setBusqueda] = useState('')
  const [form, setForm] = useState(VACIO)
  const [editandoId, setEditandoId] = useState(null)
  const [detalle, setDetalle] = useState(null)
  const [error, setError] = useState(null)
  const [exito, setExito] = useState('')
  const [categorias, setCategorias] = useState([])
  const [proveedores, setProveedores] = useState([])

  async function cargar(q = busqueda) {
    try {
      setProductos(await productosApi.listar(q))
    } catch (e) {
      setError(e)
    }
  }

  useEffect(() => {
    cargar('')
    solicitar('/categorias/').then(setCategorias).catch(() => {})
    solicitar('/proveedores/').then(setProveedores).catch(() => {})
  }, [])

  function mostrarExito(texto) {
    setError(null)
    setExito(texto)
    setTimeout(() => setExito(''), 3000)
  }

  async function verDetalle(id) {
    try {
      setDetalle(await productosApi.obtener(id))
    } catch (e) {
      setDetalle(null)
      setError(e)
    }
  }

  function editar(p) {
    setEditandoId(p.id)
    setForm({ ...VACIO, ...p, descripcion: p.descripcion || '', categoria: p.categoria || '', proveedor: p.proveedor || '' })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function cancelar() {
    setEditandoId(null)
    setForm(VACIO)
  }

  async function guardar(e) {
    e.preventDefault()
    const datos = {
      ...form,
      precio: Number(form.precio),
      stock: Number(form.stock),
      stock_minimo: Number(form.stock_minimo),
      categoria: form.categoria || null,
      proveedor: form.proveedor || null,
    }
    delete datos.id
    delete datos.actualizado
    try {
      if (editandoId) {
        await productosApi.reemplazar(editandoId, datos)
        mostrarExito('Producto actualizado.')
      } else {
        await productosApi.crear(datos)
        mostrarExito('Producto creado.')
      }
      cancelar()
      cargar()
    } catch (err) {
      setError(err)
    }
  }

  async function ajustarStock(p) {
    const valor = window.prompt(`Nuevo stock para ${p.nombre}`, p.stock)
    if (valor === null) return
    try {
      await productosApi.modificar(p.id, { stock: Number(valor) })
      mostrarExito('Stock actualizado.')
      cargar()
    } catch (err) {
      setError(err)
    }
  }

  async function eliminar(p) {
    if (!window.confirm(`¿Eliminar "${p.nombre}"?`)) return
    try {
      await productosApi.eliminar(p.id)
      mostrarExito('Producto eliminado.')
      if (detalle?.id === p.id) setDetalle(null)
      cargar()
    } catch (err) {
      setError(err)
    }
  }

  const campo = (nombre) => ({
    value: form[nombre],
    onChange: (e) => setForm({ ...form, [nombre]: e.target.value }),
  })

  return (
    <section>
      <Aviso mensaje={error?.message} campos={error?.campos} onCerrar={() => setError(null)} />
      <Aviso tipo="exito" mensaje={exito} />

      {puedeEditar ? (
        <form className="tarjeta formulario" onSubmit={guardar}>
          <h2>{editandoId ? `Editar producto #${editandoId}` : 'Nuevo producto'}</h2>
          <div className="grilla">
            <label>SKU<input {...campo('sku')} required /></label>
            <label>Nombre<input {...campo('nombre')} required /></label>
            <label>Categoría
              <select {...campo('categoria')}>
                <option value="">Sin categoría</option>
                {categorias.map((c) => <option key={c.id} value={c.nombre}>{c.nombre}</option>)}
              </select>
            </label>
            <label>Proveedor
              <select {...campo('proveedor')}>
                <option value="">Sin proveedor</option>
                {proveedores.map((c) => <option key={c.id} value={c.nombre}>{c.nombre}</option>)}
              </select>
            </label>
            <label>Precio (CLP)<input type="number" {...campo('precio')} required /></label>
            <label>Stock<input type="number" {...campo('stock')} required /></label>
            <label>Stock mínimo<input type="number" {...campo('stock_minimo')} required /></label>
            <label className="ancho">Descripción<input {...campo('descripcion')} /></label>
          </div>
          <div className="acciones">
            <button>{editandoId ? 'Guardar cambios (PUT)' : 'Crear (POST)'}</button>
            {editandoId && <button type="button" className="secundario" onClick={cancelar}>Cancelar</button>}
          </div>
        </form>
      ) : (
        <Aviso tipo="info" mensaje="Tu usuario es de solo consulta: puedes ver productos, pero no modificarlos." />
      )}

      <div className="tarjeta">
        <div className="cabecera">
          <h2>Inventario ({productos.length})</h2>
          <form onSubmit={(e) => { e.preventDefault(); cargar() }} className="buscador">
            <input placeholder="Buscar por nombre o SKU" value={busqueda} onChange={(e) => setBusqueda(e.target.value)} />
            <button className="secundario">Buscar</button>
          </form>
        </div>
        <table>
          <thead>
            <tr><th>ID</th><th>SKU</th><th>Nombre</th><th>Categoría</th><th>Proveedor</th><th>Precio</th><th>Stock</th><th>Mínimo</th><th></th></tr>
          </thead>
          <tbody>
            {productos.map((p) => (
              <tr key={p.id} className={p.stock < p.stock_minimo ? 'critico' : ''}>
                <td>{p.id}</td>
                <td>{p.sku}</td>
                <td>{p.nombre}</td>
                <td>{p.categoria || '—'}</td>
                <td>{p.proveedor || '—'}</td>
                <td>{formatoCLP(p.precio)}</td>
                <td>{p.stock}</td>
                <td>{p.stock_minimo}</td>
                <td className="botones">
                  <button className="mini secundario" onClick={() => verDetalle(p.id)}>Ver</button>
                  {puedeEditar && <button className="mini" onClick={() => editar(p)}>Editar</button>}
                  <button className="mini" onClick={() => ajustarStock(p)}>Stock</button>
                  <button className="mini peligro" onClick={() => eliminar(p)}>Eliminar</button>
                </td>
              </tr>
            ))}
            {productos.length === 0 && <tr><td colSpan="9" className="centro">Sin productos</td></tr>}
          </tbody>
        </table>
        <p className="nota">
          Los botones Stock y Eliminar se muestran a todos a propósito: si un usuario de consulta los
          usa, el backend responde 403 y la interfaz lo informa. Filas en rojo: stock bajo el mínimo.
        </p>
      </div>

      {detalle && (
        <div className="tarjeta">
          <div className="cabecera">
            <h2>Detalle (GET /productos/{detalle.id}/)</h2>
            <button className="secundario" onClick={() => setDetalle(null)}>Cerrar</button>
          </div>
          <pre>{JSON.stringify(detalle, null, 2)}</pre>
        </div>
      )}
    </section>
  )
}
