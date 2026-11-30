"use client";

import React, { useState, useEffect, useRef } from "react";
import {
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Store,
  ArrowUpRight,
  ArrowDownLeft,
  Users,
  Package,
  TrendingUp,
  AlertTriangle,
  RotateCcw,
  CheckCircle,
  XCircle,
  Clock,
  Sparkles,
  ChevronRight,
  Plus,
  Trash2,
  RefreshCw,
  Search,
  MessageSquare
} from "lucide-react";

export default function DukaanDostApp() {
  // Navigation & Tabs
  const [activeTab, setActiveTab] = useState("home"); // home, transactions, customers, inventory, reports
  const [preferredLang, setPreferredLang] = useState("hinglish"); // hinglish, hi, en

  // Voice Interaction State
  const [voiceState, setVoiceState] = useState("idle"); // idle, listening, processing, confirming, success, error
  const [transcript, setTranscript] = useState("");
  const [spokenFeedback, setSpokenFeedback] = useState("");
  const [isMuted, setIsMuted] = useState(false);
  const [pendingTransactions, setPendingTransactions] = useState([]);
  const [lastQueryAnswer, setLastQueryAnswer] = useState(null);
  const [errorMessage, setErrorMessage] = useState("");

  // Business Data State
  const [metrics, setMetrics] = useState({
    today_sales: 0,
    today_expenses: 0,
    total_udhaar: 0,
    total_transactions: 0,
    estimated_profit: 0,
    low_stock_count: 0,
    low_stock_items: [],
    recent_activity: []
  });
  const [transactions, setTransactions] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [selectedCustomer, setSelectedCustomer] = useState(null);
  const [customerLedger, setCustomerLedger] = useState([]);
  const [isRefreshing, setIsRefreshing] = useState(false);

  // Manual fallback input state
  const [textInput, setTextInput] = useState("");

  // Speech Recognition Ref
  const recognitionRef = useRef(null);
  const synthRef = useRef(null);

  // -------------------------------------------------------------------------
  // INITIAL DATA LOAD
  // -------------------------------------------------------------------------
  useEffect(() => {
    fetchDashboardMetrics();
    fetchTransactions();
    fetchCustomers();
    fetchInventory();

    // Init Speech Synth
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      synthRef.current = window.speechSynthesis;
    }
  }, []);

  const fetchDashboardMetrics = async () => {
    try {
      const res = await fetch("/api/dashboard/metrics");
      if (res.ok) {
        const data = await res.json();
        setMetrics(data);
      }
    } catch (e) {
      console.error("Failed to load metrics", e);
    }
  };

  const fetchTransactions = async () => {
    try {
      const res = await fetch("/api/transactions");
      if (res.ok) {
        const data = await res.json();
        setTransactions(data);
      }
    } catch (e) {
      console.error("Failed to load transactions", e);
    }
  };

  const fetchCustomers = async () => {
    try {
      const res = await fetch("/api/customers");
      if (res.ok) {
        const data = await res.json();
        setCustomers(data);
      }
    } catch (e) {
      console.error("Failed to load customers", e);
    }
  };

  const fetchInventory = async () => {
    try {
      const res = await fetch("/api/inventory");
      if (res.ok) {
        const data = await res.json();
        setInventory(data);
      }
    } catch (e) {
      console.error("Failed to load inventory", e);
    }
  };

  const handleRefreshAll = async () => {
    setIsRefreshing(true);
    await Promise.all([
      fetchDashboardMetrics(),
      fetchTransactions(),
      fetchCustomers(),
      fetchInventory()
    ]);
    setIsRefreshing(false);
  };

  const handleResetDemoData = async () => {
    if (!confirm("Kya aap sach me demo data reset karna chahte hain?")) return;
    try {
      const res = await fetch("/api/system/reset-demo", { method: "POST" });
      if (res.ok) {
        speakResponse("Demo data safalta-purvak reset kar diya gaya hai.");
        handleRefreshAll();
      }
    } catch (e) {
      console.error("Reset failed", e);
    }
  };

  // -------------------------------------------------------------------------
  // SPEECH SYNTHESIS (VOICE RESPONSE)
  // -------------------------------------------------------------------------
  const speakResponse = (text) => {
    if (isMuted || !text) return;
    try {
      if (synthRef.current) {
        synthRef.current.cancel(); // Stop any previous speech
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        
        // Prefer Hindi or Indian English voice if available in browser
        const voices = synthRef.current.getVoices();
        const indianVoice = voices.find(
          v => v.lang.includes("hi") || v.lang.includes("HI") || v.lang.includes("en-IN")
        );
        if (indianVoice) utterance.voice = indianVoice;
        
        synthRef.current.speak(utterance);
      }
    } catch (e) {
      console.warn("Speech synthesis error", e);
    }
  };

  // -------------------------------------------------------------------------
  // SPEECH RECOGNITION (VOICE INPUT)
  // -------------------------------------------------------------------------
  const startListening = () => {
    // If currently confirming, shopkeeper can say "Haan" or a correction
    setErrorMessage("");
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setErrorMessage(
        "Browser Speech Recognition nahi mila. Kripya niche diye gaye text box me likhiye."
      );
      return;
    }

    try {
      if (recognitionRef.current) {
        recognitionRef.current.abort();
      }

      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = preferredLang === "en" ? "en-IN" : "hi-IN";

      recognition.onstart = () => {
        setVoiceState("listening");
        setTranscript("");
      };

      recognition.onresult = (event) => {
        let currentTranscript = "";
        for (let i = 0; i < event.results.length; i++) {
          currentTranscript += event.results[i][0].transcript;
        }
        setTranscript(currentTranscript);
      };

      recognition.onerror = (event) => {
        console.error("Speech recognition error:", event.error);
        if (event.error !== "no-speech") {
          setVoiceState("error");
          setErrorMessage(`Awaaz sunne me dikkat aayi: ${event.error}`);
        } else {
          setVoiceState(pendingTransactions.length > 0 ? "confirming" : "idle");
        }
      };

      recognition.onend = () => {
        // When speech finishes, process the captured transcript
        if (transcript.trim()) {
          processSpokenCommand(transcript);
        } else {
          setVoiceState(pendingTransactions.length > 0 ? "confirming" : "idle");
        }
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      console.error("Failed to start speech recognition", err);
      setVoiceState("error");
      setErrorMessage("Microphone access shuru nahi ho paya.");
    }
  };

  const stopListening = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }
  };

  // -------------------------------------------------------------------------
  // VOICE COMMAND PROCESSING PIPELINE
  // -------------------------------------------------------------------------
  const processSpokenCommand = async (textToProcess) => {
    setVoiceState("processing");
    try {
      const response = await fetch("/api/voice/process-text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: textToProcess,
          context: { pending_count: pendingTransactions.length, pending: pendingTransactions }
        })
      });

      if (!response.ok) throw new Error("Server error processing voice");

      const result = await response.json();
      console.log("AI Extraction Result:", result);

      // Handle Voice Confirmation ("Haan, save kar do")
      const isConfirm = result.transactions?.some(
        t => t.intent === "voice_confirmation"
      );
      if (isConfirm && pendingTransactions.length > 0) {
        await executeConfirmation(pendingTransactions);
        return;
      }

      // Handle Voice Correction ("Nahi, 500 nahi 600")
      const isCorrection = result.transactions?.some(
        t => t.intent === "voice_correction"
      );
      if (isCorrection && pendingTransactions.length > 0) {
        const corrAmt = result.transactions[0].amount;
        if (corrAmt) {
          const updated = pendingTransactions.map(pt => ({
            ...pt,
            amount: corrAmt,
            description: `${pt.description || "Transaction"} (Sudhaara hua: ₹${corrAmt})`
          }));
          setPendingTransactions(updated);
          setSpokenFeedback(result.spoken_feedback);
          setVoiceState("confirming");
          speakResponse(result.spoken_feedback);
          return;
        }
      }

      // Handle Query (Asking balance, low stock, sales)
      if (result.is_query) {
        setVoiceState("success");
        setLastQueryAnswer(result.query_answer || result.spoken_feedback);
        setSpokenFeedback(result.spoken_feedback);
        speakResponse(result.spoken_feedback);
        return;
      }

      // Handle New Transaction Extraction(s) -> Require Confirmation!
      const validTxs = (result.transactions || []).filter(
        t => t.intent !== "unknown" && t.intent !== "voice_confirmation"
      );

      if (validTxs.length > 0) {
        setPendingTransactions(validTxs);
        setSpokenFeedback(result.spoken_feedback);
        setVoiceState("confirming");
        speakResponse(result.spoken_feedback);
      } else {
        setVoiceState("error");
        setSpokenFeedback(result.spoken_feedback || "Kripya dobara boliye.");
        speakResponse(result.spoken_feedback || "Kripya dobara boliye.");
      }
    } catch (err) {
      console.error(err);
      setVoiceState("error");
      setErrorMessage("AI processing me samasya aayi. Kripya punah prayas karein.");
    }
  };

  // -------------------------------------------------------------------------
  // EXECUTE CONFIRMED TRANSACTIONS
  // -------------------------------------------------------------------------
  const executeConfirmation = async (txList) => {
    setVoiceState("processing");
    try {
      const res = await fetch("/api/transactions/confirm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "confirm",
          pending_transactions: txList,
          shop_id: "shop_kirana_001"
        })
      });

      if (!res.ok) throw new Error("Failed to save transaction");

      const data = await res.json();
      setVoiceState("success");
      setPendingTransactions([]);
      setSpokenFeedback(data.spoken_feedback);
      speakResponse(data.spoken_feedback);

      // Immediately refresh dashboard, ledgers, & inventory
      await handleRefreshAll();
    } catch (e) {
      console.error(e);
      setVoiceState("error");
      setErrorMessage("Save karne me samasya aayi. Kripya punah koshish karein.");
    }
  };

  const cancelPendingTransaction = async () => {
    setPendingTransactions([]);
    setVoiceState("idle");
    setSpokenFeedback("Theek hai, entry cancel kar di gayi hai.");
    speakResponse("Theek hai, entry cancel kar di gayi hai.");
  };

  const handleDeleteTransaction = async (id) => {
    if (!confirm("Kya aap is transaction ko delete karna chahte hain?")) return;
    try {
      const res = await fetch(`/api/transactions/${id}`, { method: "DELETE" });
      if (res.ok) {
        speakResponse("Transaction delete kar diya gaya hai.");
        handleRefreshAll();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const loadCustomerLedger = async (cust) => {
    setSelectedCustomer(cust);
    try {
      const res = await fetch(`/api/customers/${cust.id}/ledger`);
      if (res.ok) {
        const ledger = await res.json();
        setCustomerLedger(ledger);
      }
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-[#FAF8F5] text-slate-800">
      {/* ----------------- TOP APP BAR ----------------- */}
      <header className="sticky top-0 z-40 bg-[#1B4D3E] text-white shadow-md">
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-800 border border-emerald-600 flex items-center justify-center text-xl shadow-inner">
              🏪
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-bold text-lg leading-tight tracking-tight">DukaanDost</h1>
                <span className="bg-amber-400 text-stone-900 text-xs font-semibold px-2 py-0.5 rounded-full">
                  Kirana AI
                </span>
              </div>
              <p className="text-xs text-emerald-200">Bolo apni dukaan se, sambhalo apna business</p>
            </div>
          </div>

          {/* Language selector & Sound Toggle & Reset */}
          <div className="flex items-center gap-2">
            <select
              value={preferredLang}
              onChange={(e) => setPreferredLang(e.target.value)}
              className="bg-emerald-800 text-white text-xs font-medium px-2.5 py-1.5 rounded-lg border border-emerald-700 outline-none focus:ring-2 focus:ring-amber-400"
            >
              <option value="hinglish">Hinglish (हिन्दी+Eng)</option>
              <option value="hi">हिन्दी (Hindi)</option>
              <option value="en">English</option>
            </select>

            <button
              onClick={() => setIsMuted(!isMuted)}
              title={isMuted ? "Unmute Spoken AI" : "Mute Spoken AI"}
              className="p-2 rounded-lg bg-emerald-800 hover:bg-emerald-700 text-emerald-100 transition"
            >
              {isMuted ? <VolumeX className="w-4 h-4 text-red-300" /> : <Volume2 className="w-4 h-4 text-emerald-300" />}
            </button>

            <button
              onClick={handleResetDemoData}
              title="Reset Demo Data"
              className="p-2 rounded-lg bg-emerald-800 hover:bg-emerald-700 text-emerald-100 transition"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="max-w-5xl mx-auto px-4 flex gap-1 border-t border-emerald-800/80 overflow-x-auto scrollbar-none">
          {[
            { id: "home", label: "🎙️ Voice Assistant", name: "Home" },
            { id: "transactions", label: "📋 Transactions", name: "Bahi Khata" },
            { id: "customers", label: "👥 Udhaar Ledger", name: "Customers" },
            { id: "inventory", label: "📦 Inventory", name: "Stock" },
            { id: "reports", label: "📊 Reports", name: "Summary" }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-2 px-3 text-xs md:text-sm font-medium whitespace-nowrap border-b-2 transition ${
                activeTab === tab.id
                  ? "border-amber-400 text-amber-300 bg-emerald-800/50"
                  : "border-transparent text-emerald-100 hover:text-white hover:bg-emerald-800/30"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </header>

      {/* ----------------- MAIN CONTENT AREA ----------------- */}
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-5">
        
        {/* ==================================================================== */}
        {/* TAB 1: HOME & VOICE ASSISTANT (PRIMARY SCREEN) */}
        {/* ==================================================================== */}
        {activeTab === "home" && (
          <div className="space-y-6">
            
            {/* --- PROMINENT VOICE MICROPHONE HERO CARD --- */}
            <div className="bg-white rounded-3xl p-6 md:p-8 shadow-sm border border-stone-200/80 text-center relative overflow-hidden">
              <div className="absolute top-0 left-0 right-0 h-2 bg-gradient-to-r from-emerald-600 via-amber-400 to-emerald-700" />
              
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 text-emerald-800 text-xs font-semibold mb-4 border border-emerald-200">
                <Sparkles className="w-3.5 h-3.5 text-amber-500" />
                <span>Bolo Aur Likho - Voice-First AI Assistant</span>
              </div>

              {/* Status Header */}
              <h2 className="text-xl md:text-2xl font-bold text-stone-800 mb-1">
                {voiceState === "listening" && "Aapki baat sun raha hoon..."}
                {voiceState === "processing" && "Samajh raha hoon aur hisaab laga raha hoon..."}
                {voiceState === "confirming" && "Kripya transaction confirm karein"}
                {voiceState === "success" && "Bahut badhiya! Kaam pura hua"}
                {voiceState === "error" && "Kuch samasya aayi"}
                {voiceState === "idle" && "Mic dabayein aur apni dukaan ka kaam bolein"}
              </h2>
              <p className="text-xs md:text-sm text-stone-500 mb-6 max-w-md mx-auto">
                Hindi ya Hinglish me bolein jaise: "Aaj 2000 ki sale hui aur Ramesh ne 500 udhaar liye"
              </p>

              {/* Central Mic Button */}
              <div className="my-6 flex justify-center items-center">
                <button
                  onClick={voiceState === "listening" ? stopListening : startListening}
                  className={`w-28 h-28 md:w-32 md:h-32 rounded-full flex flex-col items-center justify-center text-white transition-all transform active:scale-95 shadow-xl ${
                    voiceState === "listening"
                      ? "bg-red-600 animate-mic-pulse ring-8 ring-red-200"
                      : voiceState === "processing"
                      ? "bg-amber-500 ring-8 ring-amber-100"
                      : "bg-[#1B4D3E] hover:bg-[#236350] ring-8 ring-emerald-100"
                  }`}
                >
                  {voiceState === "listening" ? (
                    <>
                      <MicOff className="w-10 h-10 mb-1" />
                      <span className="text-xs font-semibold uppercase tracking-wider">Listening</span>
                    </>
                  ) : voiceState === "processing" ? (
                    <>
                      <RefreshCw className="w-10 h-10 mb-1 animate-spin" />
                      <span className="text-xs font-semibold uppercase tracking-wider">Processing</span>
                    </>
                  ) : (
                    <>
                      <Mic className="w-10 h-10 mb-1" />
                      <span className="text-xs font-semibold uppercase tracking-wider">Tap to Speak</span>
                    </>
                  )}
                </button>
              </div>

              {/* Audio Wave Visualizer when listening */}
              {voiceState === "listening" && (
                <div className="flex justify-center items-center gap-1.5 h-10 mb-3">
                  <div className="w-1.5 bg-red-500 rounded-full wave-bar-1" />
                  <div className="w-1.5 bg-red-500 rounded-full wave-bar-2" />
                  <div className="w-1.5 bg-red-600 rounded-full wave-bar-3" />
                  <div className="w-1.5 bg-red-500 rounded-full wave-bar-4" />
                  <div className="w-1.5 bg-red-500 rounded-full wave-bar-5" />
                </div>
              )}

              {/* Realtime Transcript Display */}
              {transcript && (
                <div className="bg-stone-50 border border-stone-200 rounded-2xl p-4 max-w-lg mx-auto mb-4 text-left">
                  <div className="flex items-center gap-2 text-xs font-semibold text-stone-500 uppercase tracking-wider mb-1">
                    <MessageSquare className="w-3.5 h-3.5 text-emerald-600" />
                    <span>Aapne bola (Spoken text):</span>
                  </div>
                  <p className="text-base text-stone-800 font-medium italic">
                    "{transcript}"
                  </p>
                </div>
              )}

              {/* Spoken AI Feedback Bubble */}
              {spokenFeedback && (
                <div className="bg-emerald-50/70 border border-emerald-200 rounded-2xl p-4 max-w-lg mx-auto mb-4 text-left">
                  <div className="flex items-center justify-between text-xs font-semibold text-emerald-800 uppercase tracking-wider mb-1">
                    <div className="flex items-center gap-1.5">
                      <Volume2 className="w-3.5 h-3.5 text-emerald-700" />
                      <span>DukaanDost Ka Jawab:</span>
                    </div>
                    <button
                      onClick={() => speakResponse(spokenFeedback)}
                      className="text-xs text-emerald-700 hover:underline flex items-center gap-1"
                    >
                      Dobara sunein
                    </button>
                  </div>
                  <p className="text-base text-emerald-950 font-semibold">
                    {spokenFeedback}
                  </p>
                </div>
              )}

              {/* Query Result Card if shopkeeper asked a business question */}
              {lastQueryAnswer && (
                <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 max-w-lg mx-auto mb-4 text-left">
                  <div className="text-xs font-semibold text-amber-800 uppercase tracking-wider mb-1">
                    🔍 Jankari (Result):
                  </div>
                  <div className="text-lg font-bold text-amber-900">
                    {lastQueryAnswer}
                  </div>
                </div>
              )}

              {/* --- CONFIRMATION CARD (CRITICAL REQUIREMENT) --- */}
              {voiceState === "confirming" && pendingTransactions.length > 0 && (
                <div className="bg-gradient-to-br from-amber-50 to-stone-50 border-2 border-amber-300 rounded-2xl p-5 max-w-lg mx-auto shadow-md text-left">
                  <div className="flex items-center justify-between mb-3 border-b border-amber-200 pb-2">
                    <span className="text-xs font-bold uppercase tracking-wider text-amber-900 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      <span>Kripya Check Karein ({pendingTransactions.length} actions)</span>
                    </span>
                    <span className="text-xs text-stone-500 font-medium">Bolein "Haan save kar do"</span>
                  </div>

                  {/* List of Pending Transactions to Confirm */}
                  <div className="space-y-2 mb-4">
                    {pendingTransactions.map((tx, idx) => (
                      <div key={idx} className="bg-white p-3 rounded-xl border border-stone-200 flex items-center justify-between shadow-xs">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className={`text-xs font-bold uppercase px-2 py-0.5 rounded ${
                              tx.intent.includes("sale")
                                ? "bg-emerald-100 text-emerald-800"
                                : tx.intent.includes("expense")
                                ? "bg-red-100 text-red-800"
                                : tx.intent.includes("udhaar")
                                ? "bg-amber-100 text-amber-800"
                                : "bg-blue-100 text-blue-800"
                            }`}>
                              {tx.intent === "record_sale" ? "Bikri (Sale)" :
                               tx.intent === "record_expense" ? "Kharcha (Expense)" :
                               tx.intent === "add_udhaar" ? "Udhaar Diya" :
                               tx.intent === "repay_udhaar" ? "Udhaar Jama" :
                               tx.intent === "add_inventory" ? "Stock Add" : tx.intent}
                            </span>
                            {tx.customer_name && (
                              <span className="font-semibold text-stone-800 text-sm">
                                Grahak: {tx.customer_name}
                              </span>
                            )}
                            {tx.product_name && (
                              <span className="font-semibold text-stone-800 text-sm">
                                {tx.quantity} {tx.unit} {tx.product_name}
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-stone-500 mt-1">{tx.description}</p>
                        </div>

                        {tx.amount && (
                          <div className="text-right">
                            <span className="text-lg font-extrabold text-stone-900">
                              ₹{tx.amount}
                            </span>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>

                  {/* Action Buttons: Confirm, Voice Correct, Cancel */}
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => executeConfirmation(pendingTransactions)}
                      className="flex-1 bg-emerald-700 hover:bg-emerald-800 text-white font-bold py-2.5 px-4 rounded-xl shadow transition flex items-center justify-center gap-2"
                    >
                      <CheckCircle className="w-5 h-5 text-emerald-200" />
                      <span>Haan, Save Kar Do</span>
                    </button>
                    <button
                      onClick={startListening}
                      title="Say correction, e.g. 'Nahi 600 rupaye'"
                      className="bg-amber-100 hover:bg-amber-200 text-amber-900 font-semibold py-2.5 px-3 rounded-xl border border-amber-300 transition flex items-center justify-center gap-1.5 text-xs"
                    >
                      <Mic className="w-4 h-4 text-amber-800" />
                      <span>Voice Se Sudharein</span>
                    </button>
                    <button
                      onClick={cancelPendingTransaction}
                      className="bg-stone-200 hover:bg-stone-300 text-stone-700 font-semibold py-2.5 px-3 rounded-xl transition text-xs"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}

              {/* Error Notification */}
              {errorMessage && (
                <div className="bg-red-50 border border-red-200 text-red-800 text-xs md:text-sm p-3 rounded-xl max-w-lg mx-auto mt-3 flex items-center gap-2 text-left">
                  <XCircle className="w-4 h-4 text-red-600 shrink-0" />
                  <span>{errorMessage}</span>
                </div>
              )}

              {/* Quick Suggestion Chips */}
              <div className="mt-6 pt-5 border-t border-stone-100">
                <p className="text-xs font-semibold text-stone-400 uppercase tracking-wider mb-2.5">
                  Try speaking these commands (Tap or Speak):
                </p>
                <div className="flex flex-wrap justify-center gap-2">
                  {[
                    "Aaj 2000 rupaye ki sale hui aur Ramesh ne 500 rupaye udhaar liye",
                    "Ramesh ka kitna udhaar baaki hai?",
                    "500 rupaye ka doodh kharida",
                    "Ramesh ne 200 rupaye wapas kar diye",
                    "10 packet Maggi stock mein add kar do",
                    "Kaunsa product khatam hone wala hai?",
                    "Aaj kitni sale hui?"
                  ].map((cmd, i) => (
                    <button
                      key={i}
                      onClick={() => {
                        setTranscript(cmd);
                        processSpokenCommand(cmd);
                      }}
                      className="text-xs bg-stone-100 hover:bg-emerald-50 hover:text-emerald-800 text-stone-700 font-medium px-3 py-1.5 rounded-full border border-stone-200 transition"
                    >
                      💬 "{cmd}"
                    </button>
                  ))}
                </div>
              </div>

              {/* Fallback Text Input (If microphone is unavailable in environment) */}
              <div className="mt-4 pt-4 border-t border-stone-100 max-w-lg mx-auto">
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (textInput.trim()) {
                      setTranscript(textInput);
                      processSpokenCommand(textInput);
                      setTextInput("");
                    }
                  }}
                  className="flex gap-2"
                >
                  <input
                    type="text"
                    value={textInput}
                    onChange={(e) => setTextInput(e.target.value)}
                    placeholder="Mic na chale to yahan likhein (Hindi ya English)..."
                    className="flex-1 bg-stone-50 border border-stone-300 rounded-xl px-3.5 py-2 text-xs md:text-sm outline-none focus:ring-2 focus:ring-emerald-600 focus:bg-white"
                  />
                  <button
                    type="submit"
                    className="bg-emerald-700 hover:bg-emerald-800 text-white font-medium text-xs md:text-sm px-4 py-2 rounded-xl transition"
                  >
                    Bhejo
                  </button>
                </form>
              </div>

            </div>

            {/* --- DASHBOARD QUICK METRICS GRID --- */}
            <div>
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-bold text-stone-800 text-base md:text-lg flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-emerald-700" />
                  <span>Dukaan Ki Aaj Ki Halat (Today's Business)</span>
                </h3>
                <button
                  onClick={handleRefreshAll}
                  disabled={isRefreshing}
                  className="text-xs font-semibold text-emerald-800 hover:underline flex items-center gap-1"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
                  <span>Taaza Karein (Refresh)</span>
                </button>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5">
                {/* 1. Today's Sales */}
                <div className="bg-white p-4 rounded-2xl border border-stone-200/80 shadow-xs">
                  <div className="flex items-center justify-between text-xs text-stone-500 font-medium mb-1">
                    <span>Aaj Ki Bikri (Sales)</span>
                    <ArrowUpRight className="w-4 h-4 text-emerald-600" />
                  </div>
                  <div className="text-xl md:text-2xl font-black text-emerald-800">
                    ₹{metrics.today_sales}
                  </div>
                  <span className="text-[10px] text-emerald-600 font-semibold bg-emerald-50 px-1.5 py-0.5 rounded">
                    Cash & digital
                  </span>
                </div>

                {/* 2. Today's Expenses */}
                <div className="bg-white p-4 rounded-2xl border border-stone-200/80 shadow-xs">
                  <div className="flex items-center justify-between text-xs text-stone-500 font-medium mb-1">
                    <span>Aaj Ka Kharcha</span>
                    <ArrowDownLeft className="w-4 h-4 text-red-500" />
                  </div>
                  <div className="text-xl md:text-2xl font-black text-red-700">
                    ₹{metrics.today_expenses}
                  </div>
                  <span className="text-[10px] text-red-600 font-semibold bg-red-50 px-1.5 py-0.5 rounded">
                    Samaan & kharch
                  </span>
                </div>

                {/* 3. Total Udhaar */}
                <div 
                  onClick={() => setActiveTab("customers")}
                  className="bg-white p-4 rounded-2xl border border-amber-200 shadow-xs cursor-pointer hover:border-amber-400 transition"
                >
                  <div className="flex items-center justify-between text-xs text-amber-800 font-medium mb-1">
                    <span>Total Udhaar Baaki</span>
                    <Users className="w-4 h-4 text-amber-600" />
                  </div>
                  <div className="text-xl md:text-2xl font-black text-amber-900">
                    ₹{metrics.total_udhaar}
                  </div>
                  <span className="text-[10px] text-amber-700 font-semibold bg-amber-50 px-1.5 py-0.5 rounded">
                    Grahakon se lena hai
                  </span>
                </div>

                {/* 4. Estimated Profit */}
                <div className="bg-white p-4 rounded-2xl border border-stone-200/80 shadow-xs">
                  <div className="flex items-center justify-between text-xs text-stone-500 font-medium mb-1">
                    <span>Anumanit Munafa</span>
                    <TrendingUp className="w-4 h-4 text-blue-600" />
                  </div>
                  <div className="text-xl md:text-2xl font-black text-blue-800">
                    ₹{metrics.estimated_profit}
                  </div>
                  <span className="text-[10px] text-blue-600 font-semibold bg-blue-50 px-1.5 py-0.5 rounded">
                    Gross profit
                  </span>
                </div>
              </div>
            </div>

            {/* --- RECENT ACTIVITY & LOW STOCK ALERTS --- */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Recent Activity */}
              <div className="bg-white p-5 rounded-2xl border border-stone-200/80 shadow-xs">
                <div className="flex items-center justify-between mb-3 border-b border-stone-100 pb-2">
                  <h4 className="font-bold text-sm text-stone-800 flex items-center gap-1.5">
                    <Clock className="w-4 h-4 text-emerald-700" />
                    <span>Halia Karyawahi (Recent Transactions)</span>
                  </h4>
                  <button
                    onClick={() => setActiveTab("transactions")}
                    className="text-xs font-semibold text-emerald-700 hover:underline"
                  >
                    Sabhi Dekhein &rarr;
                  </button>
                </div>

                <div className="space-y-2">
                  {metrics.recent_activity?.length > 0 ? (
                    metrics.recent_activity.map((tx) => (
                      <div key={tx.id} className="flex items-center justify-between p-2 rounded-xl bg-stone-50/70 border border-stone-100 text-xs">
                        <div>
                          <div className="font-bold text-stone-800">
                            {tx.type === "sale" ? "🟢 Bikri (Sale)" :
                             tx.type === "expense" ? "🔴 Kharcha" :
                             tx.type === "credit_given" ? `🟠 ${tx.customer_name} Udhaar` :
                             tx.type === "credit_repaid" ? `🔵 ${tx.customer_name} Jama` :
                             tx.type === "restock" ? `📦 ${tx.product_name} Restock` : tx.type}
                          </div>
                          <div className="text-[11px] text-stone-400">
                            {new Date(tx.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} • {tx.description}
                          </div>
                        </div>
                        <div className="font-extrabold text-sm text-stone-900">
                          ₹{tx.amount}
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-stone-400 py-4 text-center">Abhi tak koi transaction nahi hui.</p>
                  )}
                </div>
              </div>

              {/* Low Stock Alerts */}
              <div className="bg-white p-5 rounded-2xl border border-stone-200/80 shadow-xs">
                <div className="flex items-center justify-between mb-3 border-b border-stone-100 pb-2">
                  <h4 className="font-bold text-sm text-stone-800 flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4 text-amber-500" />
                    <span>Kam Stock Ki Cheetavani (Low Stock Alerts)</span>
                  </h4>
                  <button
                    onClick={() => setActiveTab("inventory")}
                    className="text-xs font-semibold text-emerald-700 hover:underline"
                  >
                    Stock Dekhein &rarr;
                  </button>
                </div>

                <div className="space-y-2">
                  {metrics.low_stock_items?.length > 0 ? (
                    metrics.low_stock_items.map((prod) => (
                      <div key={prod.id} className="flex items-center justify-between p-2 rounded-xl bg-amber-50/60 border border-amber-200/70 text-xs">
                        <div>
                          <div className="font-bold text-amber-950">{prod.name}</div>
                          <div className="text-[11px] text-amber-800">
                            Kam se kam {prod.min_stock_threshold} hona chahiye
                          </div>
                        </div>
                        <div className="text-right">
                          <span className="font-black text-sm text-red-600">
                            {prod.stock_quantity} {prod.unit}
                          </span>
                        </div>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-emerald-700 py-4 text-center font-medium">
                      Sabhi products ka stock theek hai!
                    </p>
                  )}
                </div>
              </div>
            </div>

          </div>
        )}

        {/* ==================================================================== */}
        {/* TAB 2: TRANSACTIONS & BAHI KHATA */}
        {/* ==================================================================== */}
        {activeTab === "transactions" && (
          <div className="bg-white rounded-3xl p-6 shadow-sm border border-stone-200/80 space-y-4">
            <div className="flex items-center justify-between border-b border-stone-100 pb-4">
              <div>
                <h2 className="text-xl font-bold text-stone-900 flex items-center gap-2">
                  <span>📋 Dukaan Ka Bahi-Khata (Transactions)</span>
                </h2>
                <p className="text-xs text-stone-500">Sabhi bikri, kharche, udhaar aur jama ka hisaab</p>
              </div>
              <button
                onClick={handleRefreshAll}
                className="p-2 rounded-xl bg-stone-100 hover:bg-stone-200 text-stone-700 transition"
              >
                <RefreshCw className="w-4 h-4" />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs md:text-sm">
                <thead>
                  <tr className="bg-stone-50 border-b border-stone-200 text-stone-600 font-semibold">
                    <th className="p-3">Waqt (Time)</th>
                    <th className="p-3">Type</th>
                    <th className="p-3">Grahak / Samaan</th>
                    <th className="p-3">Description</th>
                    <th className="p-3 text-right">Rakam (Amount)</th>
                    <th className="p-3 text-center">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {transactions.map((tx) => (
                    <tr key={tx.id} className="hover:bg-stone-50/60 transition">
                      <td className="p-3 text-stone-500 whitespace-nowrap">
                        {new Date(tx.created_at).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}
                      </td>
                      <td className="p-3 whitespace-nowrap">
                        <span className={`px-2 py-0.5 rounded text-xs font-bold uppercase ${
                          tx.type === "sale" ? "bg-emerald-100 text-emerald-800" :
                          tx.type === "expense" ? "bg-red-100 text-red-800" :
                          tx.type === "credit_given" ? "bg-amber-100 text-amber-800" :
                          tx.type === "credit_repaid" ? "bg-blue-100 text-blue-800" :
                          "bg-stone-100 text-stone-800"
                        }`}>
                          {tx.type === "sale" ? "Bikri (Sale)" :
                           tx.type === "expense" ? "Kharcha" :
                           tx.type === "credit_given" ? "Udhaar Diya" :
                           tx.type === "credit_repaid" ? "Udhaar Jama" : tx.type}
                        </span>
                      </td>
                      <td className="p-3 font-semibold text-stone-800">
                        {tx.customer_name || tx.product_name || "—"}
                      </td>
                      <td className="p-3 text-stone-600">
                        {tx.description || tx.raw_voice_text || "—"}
                      </td>
                      <td className="p-3 text-right font-black text-stone-900 whitespace-nowrap">
                        ₹{tx.amount}
                      </td>
                      <td className="p-3 text-center">
                        <button
                          onClick={() => handleDeleteTransaction(tx.id)}
                          className="p-1.5 rounded-lg text-red-500 hover:bg-red-50 transition"
                          title="Delete transaction"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ==================================================================== */}
        {/* TAB 3: CUSTOMERS & UDHAAR LEDGER */}
        {/* ==================================================================== */}
        {activeTab === "customers" && (
          <div className="space-y-5">
            <div className="bg-white rounded-3xl p-6 shadow-sm border border-stone-200/80">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-stone-100 pb-4">
                <div>
                  <h2 className="text-xl font-bold text-stone-900 flex items-center gap-2">
                    <span>👥 Grahak Udhaar Khata (Customer Ledger)</span>
                  </h2>
                  <p className="text-xs text-stone-500">
                    Aap voice se bhi pooch sakte hain: "Ramesh ka kitna udhaar baaki hai?"
                  </p>
                </div>
                <div className="bg-amber-50 border border-amber-200 px-4 py-2 rounded-2xl">
                  <div className="text-xs text-amber-800 font-medium">Kul Udhaar Baaki:</div>
                  <div className="text-xl font-black text-amber-950">₹{metrics.total_udhaar}</div>
                </div>
              </div>

              {/* Customers Grid */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5 mt-5">
                {customers.map((cust) => (
                  <div
                    key={cust.id}
                    onClick={() => loadCustomerLedger(cust)}
                    className={`p-4 rounded-2xl border transition cursor-pointer ${
                      selectedCustomer?.id === cust.id
                        ? "border-emerald-600 bg-emerald-50/40 shadow-xs"
                        : "border-stone-200 hover:border-amber-400 bg-stone-50/50"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <div className="w-8 h-8 rounded-full bg-emerald-700 text-white font-bold flex items-center justify-center text-xs">
                          {cust.name[0]}
                        </div>
                        <div>
                          <h4 className="font-bold text-stone-900 text-sm">{cust.name}</h4>
                          <span className="text-[11px] text-stone-400">{cust.phone || "No phone"}</span>
                        </div>
                      </div>
                      <ChevronRight className="w-4 h-4 text-stone-400" />
                    </div>

                    <div className="mt-3 pt-2 border-t border-stone-200/60 flex items-center justify-between text-xs">
                      <div>
                        <span className="text-stone-400 block text-[10px]">Total Udhaar: ₹{cust.total_credit_given}</span>
                        <span className="text-emerald-700 block text-[10px]">Wapas Mila: ₹{cust.total_repaid}</span>
                      </div>
                      <div className="text-right">
                        <span className="text-stone-500 block text-[10px]">Baaki (Balance):</span>
                        <span className="font-black text-base text-amber-900">₹{cust.current_balance}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Individual Customer Ledger View */}
            {selectedCustomer && (
              <div className="bg-white rounded-3xl p-6 shadow-sm border border-stone-200/80">
                <div className="flex items-center justify-between border-b border-stone-100 pb-3 mb-4">
                  <div>
                    <h3 className="text-lg font-bold text-stone-900">
                      📖 {selectedCustomer.name} Ka Udhaar-Jama History
                    </h3>
                    <p className="text-xs text-stone-500">
                      Kul Udhaar: ₹{selectedCustomer.total_credit_given} | Wapas Diya: ₹{selectedCustomer.total_repaid} |{" "}
                      <span className="font-bold text-amber-900">Baaki: ₹{selectedCustomer.current_balance}</span>
                    </p>
                  </div>
                  <button
                    onClick={() => setSelectedCustomer(null)}
                    className="text-xs font-semibold text-stone-500 hover:text-stone-800"
                  >
                    Band Karein (Close)
                  </button>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs md:text-sm">
                    <thead>
                      <tr className="bg-stone-50 border-b border-stone-200 text-stone-600 font-semibold">
                        <th className="p-2.5">Date</th>
                        <th className="p-2.5">Entry Type</th>
                        <th className="p-2.5">Rakam (Amount)</th>
                        <th className="p-2.5">Baaki (Balance After)</th>
                        <th className="p-2.5">Note</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-stone-100">
                      {customerLedger.map((row) => (
                        <tr key={row.id}>
                          <td className="p-2.5 text-stone-500">
                            {new Date(row.created_at).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}
                          </td>
                          <td className="p-2.5">
                            <span className={`px-2 py-0.5 rounded text-xs font-bold uppercase ${
                              row.entry_type === "credit_given"
                                ? "bg-amber-100 text-amber-800"
                                : "bg-blue-100 text-blue-800"
                            }`}>
                              {row.entry_type === "credit_given" ? "Udhaar Diya" : "Payment Aaya"}
                            </span>
                          </td>
                          <td className="p-2.5 font-bold text-stone-900">₹{row.amount}</td>
                          <td className="p-2.5 font-extrabold text-amber-900">₹{row.balance_after}</td>
                          <td className="p-2.5 text-stone-600">{row.note || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ==================================================================== */}
        {/* TAB 4: INVENTORY MANAGEMENT */}
        {/* ==================================================================== */}
        {activeTab === "inventory" && (
          <div className="bg-white rounded-3xl p-6 shadow-sm border border-stone-200/80 space-y-4">
            <div className="flex items-center justify-between border-b border-stone-100 pb-4">
              <div>
                <h2 className="text-xl font-bold text-stone-900 flex items-center gap-2">
                  <span>📦 Dukaan Ka Stock (Inventory)</span>
                </h2>
                <p className="text-xs text-stone-500">
                  Voice se bole: "10 packet Maggi stock mein add kar do"
                </p>
              </div>
              <button
                onClick={handleRefreshAll}
                className="p-2 rounded-xl bg-stone-100 hover:bg-stone-200 text-stone-700 transition"
              >
                <RefreshCw className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
              {inventory.map((item) => {
                const isLow = item.stock_quantity <= item.min_stock_threshold;
                return (
                  <div
                    key={item.id}
                    className={`p-4 rounded-2xl border transition ${
                      isLow ? "bg-red-50/50 border-red-200" : "bg-stone-50/50 border-stone-200"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <h4 className="font-bold text-stone-900 text-sm">{item.name}</h4>
                      {isLow && (
                        <span className="text-[10px] font-bold text-red-600 bg-red-100 px-2 py-0.5 rounded-full">
                          Low Stock!
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-stone-400 mb-2">Category: {item.category || "General"}</div>
                    
                    <div className="flex items-center justify-between pt-2 border-t border-stone-200/70 text-xs">
                      <div>
                        <span className="text-stone-500 block text-[10px]">Kharid: ₹{item.purchase_price}</span>
                        <span className="text-emerald-700 block text-[10px]">Bikri: ₹{item.selling_price}</span>
                      </div>
                      <div className="text-right">
                        <span className="text-stone-400 block text-[10px]">Available:</span>
                        <span className={`text-base font-black ${isLow ? "text-red-600" : "text-stone-900"}`}>
                          {item.stock_quantity} {item.unit}
                        </span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* ==================================================================== */}
        {/* TAB 5: REPORTS & BUSINESS INTELLIGENCE */}
        {/* ==================================================================== */}
        {activeTab === "reports" && (
          <div className="bg-white rounded-3xl p-6 shadow-sm border border-stone-200/80 space-y-6">
            <div className="border-b border-stone-100 pb-4">
              <h2 className="text-xl font-bold text-stone-900">
                📊 Dukaan Summary Aur Hisaab-Kitab (Reports)
              </h2>
              <p className="text-xs text-stone-500">
                Aap voice se pooch sakte hain: "Aaj kitni sale hui?" ya "Dukaan ka summary batao"
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-5 rounded-2xl bg-emerald-50 border border-emerald-200">
                <span className="text-xs font-semibold text-emerald-800 uppercase tracking-wider block mb-1">
                  Aaj Ki Bikri (Gross Sales)
                </span>
                <span className="text-3xl font-black text-emerald-950">₹{metrics.today_sales}</span>
                <p className="text-xs text-emerald-700 mt-2">Dukaan par aane wali direct cash bikri</p>
              </div>

              <div className="p-5 rounded-2xl bg-red-50 border border-red-200">
                <span className="text-xs font-semibold text-red-800 uppercase tracking-wider block mb-1">
                  Aaj Ka Kharcha (Expenses)
                </span>
                <span className="text-3xl font-black text-red-950">₹{metrics.today_expenses}</span>
                <p className="text-xs text-red-700 mt-2">Vendor payments, milk supply, bijli, ityadi</p>
              </div>

              <div className="p-5 rounded-2xl bg-amber-50 border border-amber-200">
                <span className="text-xs font-semibold text-amber-800 uppercase tracking-wider block mb-1">
                  Market Mein Udhaar Baaki
                </span>
                <span className="text-3xl font-black text-amber-950">₹{metrics.total_udhaar}</span>
                <p className="text-xs text-amber-700 mt-2">Grahakon se wasool kiya jane wala paisa</p>
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-stone-50 border border-stone-200">
              <h3 className="font-bold text-stone-800 text-sm mb-2">💡 DukaanDost Smart Business Insights</h3>
              <ul className="text-xs text-stone-600 space-y-1.5 list-disc pl-4">
                <li>
                  Aaj ka net cash in-hand lagbhag <b>₹{Math.max(0, metrics.today_sales - metrics.today_expenses)}</b> hai.
                </li>
                <li>
                  Ramesh aur Priya ke paas sabse zyada udhaar baaki hai. Inhe agle order par reminder diya ja sakta hai.
                </li>
                <li>
                  Maggi aur Bread ka stock low hai. Naya stock jaldi order karein taaki bikri na ruke.
                </li>
              </ul>
            </div>
          </div>
        )}

      </main>

      {/* ----------------- BOTTOM FOOTER / VOICE SHORTCUT BAR ----------------- */}
      <footer className="bg-white border-t border-stone-200 py-3 px-4 text-center text-xs text-stone-500">
        <div className="max-w-5xl mx-auto flex flex-col md:flex-row items-center justify-between gap-2">
          <span>
            <b>DukaanDost</b> • Bolo apni dukaan se, sambhalo apna business.
          </span>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1 text-emerald-800 font-semibold">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping" />
              Voice System Online
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}
