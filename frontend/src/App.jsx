import { useEffect, useState } from 'react'
import { configurarSesionExpirada, solicitar, tokens } from './api'
import Login from './components/Login'
import Productos from './components/Productos'
import Sucursal from './components/Sucursal'

const SECCIONES = [
  { id: 'productos', nombre: 'Productos' },
  { id: 'sucursal', nombre: 'Sucursal MP Shop' },
]

export default function App() {
  const [usuario, setUsuario] = useState(null)
  const [cargando, setCargando] = useState(true)
  const [aviso, setAviso] = useState('')
  const [seccion, setSeccion] = useState('productos')

  useEffect(() => {
    configurarSesionExpirada(() => {
      setUsuario(null)
      setAviso('Tu sesión expiró. Inicia sesión nuevamente.')
    })
    if (tokens.access) {
      solicitar('/auth/me/')
        .then(setUsuario)
        .catch(() => tokens.borrar())
        .finally(() => setCargando(false))
    } else {
      setCargando(false)
    }
  }, [])

  async function alIniciarSesion() {
    setAviso('')
    setUsuario(await solicitar('/auth/me/'))
  }

  function cerrarSesion() {
    tokens.borrar()
    setUsuario(null)
  }

  if (cargando) return <p className="centro">Cargando…</p>
  if (!usuario) return <Login onLogin={alIniciarSesion} avisoInicial={aviso} />

  return (
    <div className="app">
      <header className="barra">
        <h1>🎸 Bodega Music Pro</h1>
        <nav>
          {SECCIONES.map((s) => (
            <button
              key={s.id}
              className={seccion === s.id ? 'tab activa' : 'tab'}
              onClick={() => setSeccion(s.id)}
            >
              {s.nombre}
            </button>
          ))}
        </nav>
        <div className="sesion">
          <span>
            {usuario.username} · <em>{usuario.rol}</em>
          </span>
          <button className="secundario" onClick={cerrarSesion}>Salir</button>
        </div>
      </header>
      <main>
        {seccion === 'productos' && <Productos puedeEditar={usuario.puede_editar} />}
        {seccion === 'sucursal' && <Sucursal puedeEditar={usuario.puede_editar} />}
      </main>
    </div>
  )
}
