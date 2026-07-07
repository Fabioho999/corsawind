function classificationClass(text) {
  if (text.startsWith('dentro')) return 'ok'
  if (text.startsWith('assimetria leve')) return 'mild'
  return 'moderate'
}

export default function Results({ exam, viewLabels }) {
  return (
    <section className="card">
      <h2>Resultados da análise</h2>
      <p className="muted">
        Medidas estimadas por imagem 2D — achados visuais aproximados que necessitam
        correlação com avaliação física presencial.
      </p>

      {exam.photos.map((photo) => (
        <div key={photo.id} className="result-view">
          <h3>{viewLabels[photo.view] || photo.view}</h3>

          {photo.error ? (
            <div className="error-box">{photo.error}</div>
          ) : (
            <>
              <div className="result-images">
                <figure>
                  <img src={photo.file_path} alt="Foto analisada" />
                  <figcaption>Foto analisada</figcaption>
                </figure>
                {photo.annotated_path && (
                  <figure>
                    <img src={photo.annotated_path} alt="Imagem anotada" />
                    <figcaption>Imagem anotada</figcaption>
                  </figure>
                )}
              </div>

              {photo.metrics?.metrics && (
                <table className="metrics-table">
                  <thead>
                    <tr>
                      <th>Métrica</th>
                      <th>Valor</th>
                      <th>Classificação</th>
                    </tr>
                  </thead>
                  <tbody>
                    {photo.metrics.metrics.map((m, i) => (
                      <tr key={i} title={m.description}>
                        <td>{m.name}</td>
                        <td>{m.value}{m.unit}</td>
                        <td>
                          <span className={`badge ${classificationClass(m.classification)}`}>
                            {m.classification}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          )}
        </div>
      ))}
    </section>
  )
}
