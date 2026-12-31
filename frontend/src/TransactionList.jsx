import { formatDate, formatMoney } from "./format.js";

// A list of transactions. The calendar and the category list both use it.
// The calendar leaves out showDate, because every row there has the same date.
export default function TransactionList({ transactions, showDate = false }) {
  return (
    <ul className="transactions">
      {transactions.map((transaction) => (
        <li key={transaction.id}>
          {showDate && <span className="date">{formatDate(transaction.date)}</span>}
          <span className="description">{transaction.description}</span>
          {/* Purchases are stored as negative, so drop the sign */}
          <span>{formatMoney(Math.abs(transaction.amount))}</span>
        </li>
      ))}
    </ul>
  );
}
