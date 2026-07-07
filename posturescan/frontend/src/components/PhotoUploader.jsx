import { useRef, useState } from 'react'
import { api } from '../api.js'

export default function PhotoUploader({ examId, view, label, photo, onUploaded, onError }) {
  const inputRef = useRef(null)
  const [uploading, setUploading] = useState(false)

  async function handleFile(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    onError('')
    try {
      await api.uploadPhoto(examId, view, file)
      await onUploaded()
    } catch (err) {
      onError(`${label}: ${err.message}`)
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  return (
    <div className={`uploader ${photo ? 'has-photo' : ''}`}>
      <h3>{label}</h3>
      {photo ? (
        <img src={photo.file_path} alt={label} className="thumb" />
      ) : (
        <div className="placeholder">Nenhuma foto enviada</div>
      )}
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={handleFile}
        hidden
      />
      <button className="btn-secondary" disabled={uploading} onClick={() => inputRef.current?.click()}>
        {uploading ? 'Enviando…' : photo ? 'Substituir foto' : 'Enviar foto'}
      </button>
    </div>
  )
}
