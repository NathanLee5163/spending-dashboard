import { useRef, useState } from "react";
import { formatDate, formatMoney } from "./format.js";

// Sends a card's CSV to the API. When it's saved, calls onUploaded
// with the newest date in the file.
export default function UploadForm({ onUploaded }) {
  const formRef = useRef(null); // the <form> on the page, so we can read its fields
  const [labels, setLabels] = useState([]); // labels used before, to suggest them
  const [fileName, setFileName] = useState("");
  const [dragging, setDragging] = useState(false);
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState("");
  const [unreadable, setUnreadable] = useState([]); // lines the API couldn't read
  const [question, setQuestion] = useState(null); // a purchase the API is unsure about

  // Runs when "Add CSV" is opened or closed
  async function handleToggle(event) {
    if (!event.currentTarget.open) return;
    try {
      const response = await fetch("/api/labels");
      if (response.ok) setLabels(await response.json());
    } catch (error) {
      console.error(error); // only suggestions, so the form still works without them
    }
  }

  function clearResult() {
    setMessage("");
    setUnreadable([]);
    setQuestion(null);
  }

  // Runs when a file is dropped or chosen
  function handleFile(event) {
    setFileName(event.target.files[0]?.name ?? "");
    clearResult();
  }

  // exampleWasSpent is only given when the user answers the question
  async function upload(exampleWasSpent) {
    // FormData collects every field by its name: file and label
    const data = new FormData(formRef.current);
    if (exampleWasSpent !== undefined) data.append("example_was_spent", exampleWasSpent);
    setSending(true);
    clearResult();

    try {
      const response = await fetch("/api/uploads", { method: "POST", body: data });
      if (response.ok) {
        const result = await response.json();
        setMessage(describe(result));
        setUnreadable(result.unreadable);
        formRef.current.reset();
        setFileName("");
        onUploaded(result.latest);
      } else if (response.status === 400) {
        const { detail } = await response.json(); // the API explains what's wrong
        setMessage(detail);
      } else if (response.status === 409) {
        const { detail } = await response.json(); // the API needs an answer first
        setQuestion(detail);
      } else {
        throw new Error(`The API answered ${response.status}`);
      }
    } catch (error) {
      console.error(error);
      setMessage("The upload didn't work. Are the API and database running?");
    }
    setSending(false);
  }

  function handleSubmit(event) {
    event.preventDefault(); // stop the browser from leaving the page
    upload();
  }

  return (
    <details className="upload" onToggle={handleToggle}>
      <summary>Add CSV</summary>
      <form ref={formRef} onSubmit={handleSubmit}>
        {/* The file input is invisible and covers the whole box. Browsers let you
            drop a file on a file input, so dropping and clicking both work. */}
        <div className={dragging ? "drop-zone dragging" : "drop-zone"}>
          <span>{fileName || "Drop your CSV here, or click to choose it"}</span>
          <input
            type="file"
            name="file"
            accept=".csv"
            aria-label="CSV file"
            required
            onChange={handleFile}
            onDragEnter={() => setDragging(true)}
            onDragLeave={() => setDragging(false)}
            onDrop={() => setDragging(false)}
          />
        </div>
        <label>
          Label (use the same one for this card every time)
          <input
            type="text"
            name="label"
            list="labels"
            placeholder="Chase"
            autoComplete="off"
            required
          />
          <datalist id="labels">
            {labels.map((label) => (
              <option key={label} value={label} />
            ))}
          </datalist>
        </label>
        <button disabled={sending}>{sending ? "Uploading…" : "Upload"}</button>
      </form>

      <div role="status">
        {message && <p>{message}</p>}
        {unreadable.length > 0 && (
          <details>
            <summary>{count(unreadable.length, "line")} couldn't be read</summary>
            <ul>
              {unreadable.map(({ line, reason }) => (
                <li key={line}>
                  Line {line}: {reason}
                </li>
              ))}
            </ul>
          </details>
        )}
        {question && (
          <div className="question">
            <p>
              This file doesn't make clear which amounts are purchases. Did you spend this, or get
              it back? {question.description}, {formatMoney(Number(question.amount))} on{" "}
              {formatDate(question.date)}
            </p>
            <button onClick={() => upload(true)}>I spent it</button>
            <button onClick={() => upload(false)}>I got it back</button>
          </div>
        )}
      </div>
    </details>
  );
}

// Turn the API's answer into a sentence for the user
function describe({ added, skipped, kinds }) {
  const purchases = count(kinds.purchase ?? 0, "purchase");
  const refunds = count(kinds.refund ?? 0, "refund");
  const payments = count(kinds.transfer ?? 0, "card payment");
  return (
    `Added ${added} new. Skipped ${skipped} you already had. ` +
    `The file has ${purchases}, ${refunds} and ${payments}.`
  );
}

// count(1, "refund") -> "1 refund", count(2, "refund") -> "2 refunds"
function count(number, word) {
  return `${number} ${word}${number === 1 ? "" : "s"}`;
}
