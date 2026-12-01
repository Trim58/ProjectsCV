"use client";

import { useState } from "react";

import { analyzeImage, fetchSampleReceipt, saveExpense } from "@/lib/api";
import { CATEGORIES, formatMoney, type AnalyzeResult } from "@/lib/types";

export function Analyzer() {
  const [preview, setPreview] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [merchant, setMerchant] = useState("");
  const [amount, setAmount] = useState("");
  const [category, setCategory] = useState("other");
  const [date, setDate] = useState("");

  async function run(file: File) {
    setBusy(true);
    setMessage(null);
    setPreview(URL.createObjectURL(file));
    try {
      const analyzed = await analyzeImage(file);
      setResult(analyzed);
      setMerchant(analyzed.suggested.merchant);
      setAmount(analyzed.suggested.amount != null ? String(analyzed.suggested.amount) : "");
      setCategory(analyzed.suggested.category);
      setDate(analyzed.suggested.date);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Analyze failed");
    } finally {
      setBusy(false);
    }
  }

  async function onSave() {
    const parsed = Number.parseFloat(amount);
    if (!merchant.trim() || Number.isNaN(parsed) || parsed <= 0) {
      setMessage("Merchant and a positive amount are required.");
      return;
    }
    setBusy(true);
    try {
      await saveExpense({
        merchant,
        amount: parsed,
        category,
        date,
        note: "",
        receipt_filename: result?.receipt_filename,
        ocr_text: result?.ocr.full_text,
        source: "dashboard",
      });
      setMessage("Saved to the shared expense list.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Save failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Receipt analyzer</h1>
        <p className="mt-1 text-slate-400">
          Upload an image. The API runs SqueezeNet (ImageNet) plus RapidOCR, then suggests a category and total.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-dashed border-slate-700 bg-slate-900/40 p-6">
          <input
            type="file"
            accept="image/*"
            className="block w-full text-sm text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-teal-400 file:px-4 file:py-2 file:font-semibold file:text-slate-950"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void run(file);
            }}
          />
          <button
            type="button"
            disabled={busy}
            onClick={async () => {
              const sample = await fetchSampleReceipt();
              await run(sample);
            }}
            className="mt-4 rounded-xl border border-slate-700 px-4 py-2 text-sm font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-50"
          >
            {busy ? "Running models…" : "Try the sample Starbucks receipt"}
          </button>
          {preview ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={preview} alt="Receipt preview" className="mt-6 max-h-80 rounded-xl border border-slate-800 object-contain" />
          ) : null}
        </section>

        <section className="space-y-4">
          {result ? (
            <>
              <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
                <h2 className="font-medium">Image classifier</h2>
                <p className="text-xs text-slate-500">{result.vision.model}</p>
                <ul className="mt-3 space-y-2">
                  {(result.vision.top.length ? result.vision.top : [{ label: result.vision.error || "No vision output", score: 0 }]).map(
                    (item) => (
                      <li key={item.label}>
                        <div className="flex justify-between text-sm">
                          <span>{item.label}</span>
                          <span className="text-slate-400">{(item.score * 100).toFixed(1)}%</span>
                        </div>
                        <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-800">
                          <div className="h-full bg-teal-400" style={{ width: `${Math.min(item.score * 100, 100)}%` }} />
                        </div>
                      </li>
                    ),
                  )}
                </ul>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
                <h2 className="font-medium">Expense category</h2>
                <p className="mt-1 text-2xl font-semibold capitalize text-teal-300">
                  {result.category.label}{" "}
                  <span className="text-sm font-normal text-slate-400">
                    {(result.category.confidence * 100).toFixed(0)}%
                  </span>
                </p>
                <pre className="mt-3 max-h-40 overflow-auto whitespace-pre-wrap text-xs text-slate-400">
                  {result.ocr.full_text || result.ocr.error || "No OCR text"}
                </pre>
              </div>

              <div className="grid gap-3 rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
                <input
                  value={merchant}
                  onChange={(event) => setMerchant(event.target.value)}
                  className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2"
                />
                <input
                  value={amount}
                  onChange={(event) => setAmount(event.target.value)}
                  className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2"
                />
                <select
                  value={category}
                  onChange={(event) => setCategory(event.target.value)}
                  className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2"
                >
                  {CATEGORIES.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.label}
                    </option>
                  ))}
                </select>
                <input
                  value={date}
                  onChange={(event) => setDate(event.target.value)}
                  className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2"
                />
                <button
                  type="button"
                  onClick={() => void onSave()}
                  disabled={busy}
                  className="rounded-xl bg-teal-400 px-4 py-2 font-semibold text-slate-950 disabled:opacity-50"
                >
                  Save expense {amount ? `(${formatMoney(Number(amount) || 0)})` : ""}
                </button>
              </div>
            </>
          ) : (
            <p className="text-slate-500">Upload a photo or run the sample to see OCR and classifier output.</p>
          )}
          {message ? <p className="text-sm text-teal-300">{message}</p> : null}
        </section>
      </div>
    </div>
  );
}
