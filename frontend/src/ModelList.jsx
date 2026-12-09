// The active models, from GET /models?active=true.
export default function ModelList({ models }) {
  return (
    <>
      <h1>Run a model</h1>
      <p className="lede">
        Pick a model, set its parameters, and watch it run. Each model runs in its
        own process on the Indra API server.
      </p>
      <ul className="cards">
        {models.map((m) => (
          <li key={m.modelID}>
            <a className="card" href={`#/model/${m.modelID}`}>
              <h2>{m.name}</h2>
              <p>{m.doc}</p>
              {m.shows && <p className="shows"><strong>It shows:</strong> {m.shows}</p>}
              <span className="go">Run it →</span>
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}
