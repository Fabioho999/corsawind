export default function Guidelines({ items }) {
  return (
    <section className="card">
      <h2>Padronização do exame</h2>
      <p className="muted">
        Para medidas confiáveis, capture as quatro fotos seguindo estas orientações:
      </p>
      <ul className="guidelines">
        {items.map((g, i) => (
          <li key={i}>{g}</li>
        ))}
      </ul>
    </section>
  )
}
