import { useEffect, useState } from "react";

// The API's name for each bank -> the name we show
const BANK_NAMES = {
  sample: "Sample (made-up data)",
  chase_card: "Chase",
  bank_of_america_card: "Bank of America",
  citi_card: "Citi",
  capital_one_card: "Capital One",
  discover_card: "Discover",
  amex_card: "American Express",
  us_bank_card: "U.S. Bank",
};

// Sends a bank's CSV to the API. Calls onUploaded when it's saved.
export default function UploadForm({ onUploaded }) {
  const [banks, setBanks] = useState([]);
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState("");

  // Get the banks for the menu once, when the page opens
  useEffect(() => {
    async function loadBanks() {
      try {
        const response = await fetch("/api/banks");
        if (!response.ok) throw new Error(`The API answered ${response.status}`);
        setBanks(await response.json());
      } catch (error) {
        console.error(error);
        setMessage("Can't load the list of banks. Start the API, then refresh the page.");
      }
    }
    loadBanks();
  }, []);

  async function upload(event) {
    event.preventDefault(); // stop the browser from leaving the page
    const form = event.currentTarget;
    setSending(true);
    setMessage("");

    try {
      // FormData collects every field by its name: bank, file and account
      const response = await fetch("/api/uploads", { method: "POST", body: new FormData(form) });
      if (response.ok) {
        const { added, skipped } = await response.json();
        setMessage(`Added ${added} new. Skipped ${skipped} you already had.`);
        form.reset();
        onUploaded();
      } else if (response.status === 400) {
        const { detail } = await response.json(); // the API explains what's wrong
        setMessage(detail);
      } else {
        throw new Error(`The API answered ${response.status}`);
      }
    } catch (error) {
      console.error(error);
      setMessage("The upload didn't work. Are the API and database running?");
    }
    setSending(false);
  }

  return (
    <details className="upload">
      <summary>Add CSV</summary>
      <form onSubmit={upload}>
        <label>
          Bank
          <select name="bank" defaultValue="" required>
            <option value="" disabled>
              Choose your bank
            </option>
            {banks.map((bank) => (
              <option key={bank} value={bank}>
                {BANK_NAMES[bank] ?? bank}
              </option>
            ))}
          </select>
        </label>
        <label>
          CSV file
          <input type="file" name="file" accept=".csv" required />
        </label>
        <label>
          Card name (only for a second card at the same bank)
          <input type="text" name="account" autoComplete="off" />
        </label>
        <button disabled={sending}>{sending ? "Uploading…" : "Upload"}</button>
      </form>
      <p role="status">{message}</p>
    </details>
  );
}
