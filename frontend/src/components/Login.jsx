import { useState } from 'react'
import { iniciarSesion } from '../api'
import Aviso from './Aviso'

export default function Login({ onLogin, avisoInicial }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  async function enviar(e) {
    e.preventDefault()
    setError('')
    setEnviando(true)
    try {
      await iniciarSesion(username, password)
      await onLogin()
    } catch (err) {
      setError(err.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="login">
      <form onSubmit={enviar} className="tarjeta">
        <h1>🎸 Bodega Music Pro</h1>
        <p className="sub">Inicia sesión para administrar el inventario</p>
        <Aviso tipo="info" mensaje={!error ? avisoInicial : ''} />
        <Aviso mensaje={error} />
        <label>
          Usuario
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoFocus required />
        </label>
        <label>
          Contraseña
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        <button disabled={enviando}>{enviando ? 'Ingresando…' : 'Ingresar'}</button>
      </form>
    </div>
  )
}
