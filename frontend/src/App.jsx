import { useEffect, useMemo, useState } from "react";
import { api, initialApi, saveApi } from "./api.js";
import ModelList from "./ModelList.jsx";
import ModelRunner from "./ModelRunner.jsx";

// Routes live in the hash: #/ lists the models, #/model/6 runs model 6.
function useRoute() {
  const read = () => window.location.hash.replace(/^#/, "") || "/";
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const onHash = () => setRoute(read());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  return route;
}

export default function App() {
  const route = useRoute();
  const [base, setBase] = useState(initialApi);
  const client = useMemo(() => api(base), [base]);
  const [status, setStatus] = useState("checking"); // checking | up | down
  const [models, setModels] = useState(null);
  const [tries, setTries] = useState(0);

  useEffect(() => {
    let live = true;
    setStatus("checking");
    client
      .models()
      .then((list) => {
        if (!live) return;
        setModels(list);
        setStatus("up");
      })
      .catch(() => live && setStatus("down"));
    return () => {
      live = false;
    };
  }, [client, tries]);

  const match = route.match(/^\/model\/(\d+)/);
  const model = match && models && models.find((m) => String(m.modelID) === match[1]);

  return (
    <div className="app">
      <header className="bar">
        <a className="brand" href="../index.html">Indra</a>
        <nav>
          <a href="#/">Models</a>
          <a href="../index.html#how">How it works</a>
          <a href="https://github.com/gcallah/indras_net">Code</a>
        </nav>
        <ApiSetting
          base={base}
          status={status}
          onChange={(url) => {
            saveApi(url);
            setBase(url);
          }}
        />
      </header>

      <main className="wrap">
        {status === "down" && (
          <Offline base={base} onRetry={() => setTries((t) => t + 1)} />
        )}
        {status === "checking" && <p className="muted">Connecting to the Indra API…</p>}
        {status === "up" && !match && <ModelList models={models} />}
        {status === "up" && match && !model && (
          <p>
            There is no active model {match[1]}. <a href="#/">See the models</a>.
          </p>
        )}
        {status === "up" && model && (
          <ModelRunner key={`${base} ${model.modelID}`} client={client} model={model} />
        )}
      </main>
    </div>
  );
}

function ApiSetting({ base, status, onChange }) {
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState(base);
  if (editing) {
    return (
      <form
        className="api-setting"
        onSubmit={(e) => {
          e.preventDefault();
          setEditing(false);
          onChange(value.trim());
        }}
      >
        <input
          aria-label="Indra API address"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          autoFocus
        />
        <button type="submit">Use</button>
      </form>
    );
  }
  return (
    <button
      className={`api-setting status-${status}`}
      title="Change the API address"
      onClick={() => {
        setValue(base);
        setEditing(true);
      }}
    >
      <span className="dot" aria-hidden="true" />
      API: {base.replace(/^https?:\/\//, "")}
    </button>
  );
}

function Offline({ base, onRetry }) {
  return (
    <section className="panel offline">
      <h1>Start the Indra API</h1>
      <p>
        The models run in Python, on the Indra API server. This page could not
        reach it at <code>{base}</code>.
      </p>
      <p>To run one on your own machine:</p>
      <pre>{`git clone https://github.com/gcallah/indras_net.git
cd indras_net
make venv
make api`}</pre>
      <p className="muted">
        <code>make api PORT=8001</code> uses another port; set the address above to
        match. Your browser may ask whether this page may reach your local network:
        allow it.
      </p>
      <button className="primary" onClick={onRetry}>Try again</button>
    </section>
  );
}
