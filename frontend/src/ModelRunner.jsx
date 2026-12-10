import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./api.js";
import PropsForm from "./PropsForm.jsx";
import Grid from "./Grid.jsx";
import PopChart from "./PopChart.jsx";

// One model: its parameters, a running copy on the server, and views of it.
//   GET  /models/props/<id>     the parameters and their defaults
//   PUT  /models/props/<id>     create a model from them; returns the model
//   PUT  /models/run/<n>        run it n periods; returns the model
//   GET  /user/msgs/<exec_key>  the model's messages (period census)
//   DELETE /modelmanager/clear/<exec_key>  end its process
export default function ModelRunner({ client, model }) {
  const [props, setProps] = useState(null);
  const [state, setState] = useState(null); // the model, as the API returns it
  const [msgs, setMsgs] = useState("");
  const [busy, setBusy] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [periods, setPeriods] = useState(10);
  const [error, setError] = useState(null);
  const execKey = useRef(null);
  const lastProps = useRef(null);
  const [notice, setNotice] = useState(null);
  const playRef = useRef(false);

  const release = useCallback(() => {
    if (execKey.current) client.clearOnExit(execKey.current);
    execKey.current = null;
  }, [client]);

  const create = useCallback(
    async (p) => {
      playRef.current = false;
      setPlaying(false);
      setBusy(true);
      setError(null);
      setNotice(null);
      lastProps.current = p;
      try {
        if (execKey.current) {
          await client.clear(execKey.current).catch(() => {});
          execKey.current = null;
        }
        const m = await client.create(model.modelID, p);
        execKey.current = m.exec_key;
        setState(m);
        setMsgs("");
      } catch (e) {
        setError(e.message);
      } finally {
        setBusy(false);
      }
    },
    [client, model.modelID]
  );

  // Load the parameters, then make a model from the defaults.
  useEffect(() => {
    let live = true;
    client
      .props(model.modelID)
      .then((p) => {
        if (!live) return;
        setProps(p);
        create(p);
      })
      .catch((e) => live && setError(e.message));
    window.addEventListener("pagehide", release);
    return () => {
      live = false;
      window.removeEventListener("pagehide", release);
      release();
    };
  }, [client, model.modelID, create, release]);

  // One request at a time: each run waits for the last one to come back.
  // The server ends a model's process when it restarts (as it does when the
  // site is updated) or when the model has sat idle for an hour; then the
  // model is made again from the same parameters and the run goes ahead.
  const runOnce = useCallback(
    async (n) => {
      let m;
      try {
        m = await client.run(execKey.current, n);
      } catch (e) {
        if (!(e instanceof ApiError && e.status === 404 && lastProps.current)) throw e;
        const fresh = await client.create(model.modelID, lastProps.current);
        execKey.current = fresh.exec_key;
        setNotice(
          "The server had shut this model down (it does when the site is " +
            "updated, or after an hour idle), so it was started again with " +
            "the same parameters, from period 0."
        );
        m = await client.run(execKey.current, n);
      }
      setState(m);
      const text = await client.msgs(execKey.current).catch(() => "");
      setMsgs(typeof text === "string" ? text : "");
    },
    [client, model.modelID]
  );

  const run = async () => {
    setBusy(true);
    setError(null);
    try {
      await runOnce(Math.max(1, Math.min(1000, Number(periods) || 1)));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const play = async () => {
    if (playRef.current) {
      playRef.current = false;
      setPlaying(false);
      return;
    }
    playRef.current = true;
    setPlaying(true);
    setError(null);
    try {
      while (playRef.current && execKey.current) {
        await runOnce(1);
        await new Promise((r) => setTimeout(r, 120));
      }
    } catch (e) {
      setError(e.message);
    } finally {
      playRef.current = false;
      setPlaying(false);
    }
  };

  const scatter = model.graph === "scatter";
  const ready = state && execKey.current;

  return (
    <article className="runner">
      <p className="crumbs">
        <a href="#/">Models</a> / {model.name}
      </p>
      <h1>{model.name}</h1>
      <p className="lede">{model.doc}</p>
      {model.shows && (
        <p className="lede shows"><strong>It shows:</strong> {model.shows}</p>
      )}

      <div className="layout">
        <aside className="panel side">
          <h2>Parameters</h2>
          {props ? (
            <PropsForm
              props={props}
              disabled={busy || playing}
              onSubmit={(p) => {
                setProps(p);
                create(p);
              }}
            />
          ) : (
            <p className="muted">Loading…</p>
          )}
        </aside>

        <section className="main">
          <div className="controls panel">
            <button className="primary" onClick={play} disabled={!ready || (busy && !playing)}>
              {playing ? "Pause" : "Play"}
            </button>
            <span className="or">or run</span>
            <input
              type="number"
              min="1"
              max="1000"
              value={periods}
              onChange={(e) => setPeriods(e.target.value)}
              aria-label="Periods to run"
              disabled={busy || playing}
            />
            <button onClick={run} disabled={!ready || busy || playing}>
              periods
            </button>
            <span className="period">
              Period <strong>{state ? state.period : "–"}</strong>
            </span>
            {busy && !playing && <span className="muted">working…</span>}
          </div>

          {error && <p className="error">{error}</p>}
          {notice && !error && <p className="notice">{notice}</p>}

          {state && (
            <>
              {scatter && (
                <figure className="panel">
                  <Grid env={state.env} />
                </figure>
              )}
              <figure className="panel">
                <figcaption>Period by period</figcaption>
                <PopChart env={state.env} />
              </figure>
              {msgs && (
                <details className="panel log">
                  <summary>Model messages</summary>
                  <pre>{msgs.length > 6000 ? "…" + msgs.slice(-6000) : msgs}</pre>
                </details>
              )}
            </>
          )}
        </section>
      </div>
    </article>
  );
}
