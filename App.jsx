import React, { useState, useEffect, useRef, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Sparkles, Play, Code2, Moon, SunMedium, Settings, History, Star,
  Menu, X, Send, Loader2, AlertCircle, Copy, Check, Keyboard,
  Gamepad2, ChevronRight, Trash2, RefreshCw, Plus, Search,
  ArrowLeft, PanelLeftClose, PanelLeft, Wand2, Zap, Heart,
  MonitorSmartphone, TerminalSquare, CircleDot, LogOut, User,
  Mail, Lock, UserPlus, LogIn, Square
} from "lucide-react";

import * as api from "./lib/api.js";


/* ------------------------------------------------------------------ */
/*  HELPERS                                                            */
/* ------------------------------------------------------------------ */

function timeAgo(isoString) {
  if (!isoString) return "";
  const then = new Date(isoString).getTime();
  if (Number.isNaN(then)) return "";
  const seconds = Math.max(0, Math.floor((Date.now() - then) / 1000));
  if (seconds < 60) return "Just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days === 1) return "Yesterday";
  if (days < 7) return `${days}d ago`;
  return new Date(isoString).toLocaleDateString();
}

/* ------------------------------------------------------------------ */
/*  DUMMY HISTORY DATA (removed)                                       */
/* ------------------------------------------------------------------ */

/* Games are loaded from the backend after login (see App()'s useEffect). */

const EXAMPLE_PROMPTS = [
  "A blue circle that collects stars while avoiding moving red enemies",
  "A purple square platformer jumping across floating gold platforms",
  "A lime green dot dodging orange enemies in a dark arena",
  "A pink circle collecting cyan gems while avoiding patrolling enemies",
];

const THINKING_STEPS = [
  "Parsing your prompt…",
  "Designing game entities…",
  "Wiring up physics and controls…",
  "Writing the render loop…",
  "Optimizing frame updates…",
];

/* ------------------------------------------------------------------ */
/*  SMALL PRESENTATIONAL COMPONENTS                                   */
/* ------------------------------------------------------------------ */

function Logo({ dark }) {
  return (
    <div className="flex items-center gap-2 select-none">
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center bg-gradient-to-br from-violet-500 to-indigo-600 shadow-lg shadow-violet-900/30`}>
        <Gamepad2 className="w-4.5 h-4.5 text-white" size={18} />
      </div>
      <span className={`font-semibold tracking-tight text-[17px] ${dark ? "text-slate-100" : "text-slate-900"}`} style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
        Logic<span className="text-violet-400">Land</span>
      </span>
    </div>
  );
}

function IconButton({ dark, onClick, title, children, active }) {
  return (
    <button
      onClick={onClick}
      title={title}
      className={`w-9 h-9 flex items-center justify-center rounded-lg border transition-colors
        ${active
          ? (dark ? "bg-violet-600/20 border-violet-500/40 text-violet-300" : "bg-violet-50 border-violet-200 text-violet-600")
          : (dark ? "border-slate-800 text-slate-400 hover:text-slate-100 hover:bg-slate-800/60" : "border-slate-200 text-slate-500 hover:text-slate-900 hover:bg-slate-100")}`}
    >
      {children}
    </button>
  );
}

function Toasts({ toasts, dark }) {
  return (
    <div className="fixed bottom-5 right-5 z-[100] flex flex-col gap-2 w-[300px]">
      <AnimatePresence>
        {toasts.map((t) => (
          <motion.div
            key={t.id}
            initial={{ opacity: 0, y: 12, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, x: 40 }}
            transition={{ duration: 0.22 }}
            className={`flex items-start gap-2.5 rounded-xl border px-3.5 py-3 shadow-xl backdrop-blur-md
              ${dark ? "bg-slate-900/95 border-slate-700" : "bg-white/95 border-slate-200"}`}
          >
            {t.type === "error" ? (
              <AlertCircle className="w-4.5 text-rose-400 shrink-0 mt-0.5" size={18} />
            ) : t.type === "success" ? (
              <Check className="w-4.5 text-lime-400 shrink-0 mt-0.5" size={18} />
            ) : (
              <Sparkles className="w-4.5 text-violet-400 shrink-0 mt-0.5" size={18} />
            )}
            <p className={`text-[13px] leading-snug ${dark ? "text-slate-200" : "text-slate-700"}`}>{t.message}</p>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}

function AnimatedBackground({ dark }) {
  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
      <div
        className="absolute inset-0"
        style={{
          backgroundImage: `radial-gradient(${dark ? "rgba(148,130,255,0.16)" : "rgba(124,108,246,0.10)"} 1px, transparent 1px)`,
          backgroundSize: "26px 26px",
          maskImage: "radial-gradient(circle at 50% 30%, black 10%, transparent 70%)",
        }}
      />
      <motion.div
        animate={{ x: [0, 60, -20, 0], y: [0, 40, 0, 0] }}
        transition={{ duration: 26, repeat: Infinity, ease: "easeInOut" }}
        className={`absolute -top-40 -left-32 w-[520px] h-[520px] rounded-full blur-3xl ${dark ? "bg-violet-700/25" : "bg-violet-300/40"}`}
      />
      <motion.div
        animate={{ x: [0, -50, 30, 0], y: [0, -30, 20, 0] }}
        transition={{ duration: 30, repeat: Infinity, ease: "easeInOut" }}
        className={`absolute top-1/3 -right-40 w-[560px] h-[560px] rounded-full blur-3xl ${dark ? "bg-indigo-700/20" : "bg-indigo-200/50"}`}
      />
      <motion.div
        animate={{ x: [0, 30, -30, 0], y: [0, 20, -20, 0] }}
        transition={{ duration: 22, repeat: Infinity, ease: "easeInOut" }}
        className={`absolute bottom-0 left-1/3 w-[420px] h-[420px] rounded-full blur-3xl ${dark ? "bg-lime-500/10" : "bg-lime-200/40"}`}
      />
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  SIDEBAR                                                            */
/* ------------------------------------------------------------------ */

function Sidebar({ dark, history, activeId, onSelect, onNew, onToggleFavorite, onDelete, mobileOpen, setMobileOpen, collapsed, search, setSearch, user, onLogout }) {
  const filtered = history.filter((g) => g.title.toLowerCase().includes(search.toLowerCase()));
  const favorites = filtered.filter((g) => g.favorite);
  const recent = filtered.filter((g) => !g.favorite);

  const panel = (
    <div className={`flex flex-col h-full ${dark ? "bg-slate-950/95 border-slate-800" : "bg-white border-slate-200"} border-r`}>
      <div className="p-4 flex items-center justify-between">
        <Logo dark={dark} />
        <button onClick={() => setMobileOpen(false)} className={`md:hidden ${dark ? "text-slate-400" : "text-slate-500"}`}>
          <X size={18} />
        </button>
      </div>

      <div className="px-3 pb-3">
        <button
          onClick={onNew}
          className="w-full flex items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 text-white text-[13.5px] font-medium py-2.5 shadow-lg shadow-violet-950/30 transition-all active:scale-[0.98]"
        >
          <Plus size={16} /> New game
        </button>
      </div>

      <div className="px-3 pb-2">
        <div className={`flex items-center gap-2 rounded-lg border px-2.5 py-1.5 ${dark ? "bg-slate-900 border-slate-800" : "bg-slate-50 border-slate-200"}`}>
          <Search size={14} className={dark ? "text-slate-500" : "text-slate-400"} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search games…"
            className={`bg-transparent outline-none text-[13px] w-full ${dark ? "text-slate-200 placeholder-slate-600" : "text-slate-800 placeholder-slate-400"}`}
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-3 pb-4 space-y-5 mt-1">
        {favorites.length > 0 && (
          <div>
            <p className={`text-[11px] font-semibold uppercase tracking-wider px-1 mb-1.5 ${dark ? "text-slate-500" : "text-slate-400"}`}>Favorites</p>
            <div className="space-y-1">
              {favorites.map((g) => (
                <HistoryItem key={g.id} game={g} dark={dark} active={g.id === activeId} onSelect={onSelect} onToggleFavorite={onToggleFavorite} onDelete={onDelete} />
              ))}
            </div>
          </div>
        )}

        <div>
          <p className={`text-[11px] font-semibold uppercase tracking-wider px-1 mb-1.5 ${dark ? "text-slate-500" : "text-slate-400"}`}>Recent</p>
          {recent.length > 0 ? (
            <div className="space-y-1">
              {recent.map((g) => (
                <HistoryItem key={g.id} game={g} dark={dark} active={g.id === activeId} onSelect={onSelect} onToggleFavorite={onToggleFavorite} onDelete={onDelete} />
              ))}
            </div>
          ) : filtered.length === 0 ? (
            <div className={`text-center py-8 px-2 rounded-lg border border-dashed ${dark ? "border-slate-800" : "border-slate-200"}`}>
              <History size={20} className={`mx-auto mb-2 ${dark ? "text-slate-700" : "text-slate-300"}`} />
              <p className={`text-[12.5px] ${dark ? "text-slate-500" : "text-slate-400"}`}>No games match your search.</p>
            </div>
          ) : null}
        </div>
      </div>

      {user && (
        <div className={`px-3 pb-2 flex items-center justify-between border-t pt-3 ${dark ? "border-slate-800" : "border-slate-200"}`}>
          <div className="flex items-center gap-2 min-w-0">
            <div className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 ${dark ? "bg-slate-800 text-slate-300" : "bg-slate-100 text-slate-600"}`}>
              <User size={13} />
            </div>
            <span className={`text-[12.5px] font-medium truncate ${dark ? "text-slate-300" : "text-slate-700"}`}>{user.username}</span>
          </div>
          <button
            onClick={onLogout}
            title="Log out"
            className={`w-7 h-7 flex items-center justify-center rounded-md shrink-0 ${dark ? "text-slate-500 hover:text-rose-400 hover:bg-slate-800" : "text-slate-400 hover:text-rose-500 hover:bg-slate-100"}`}
          >
            <LogOut size={14} />
          </button>
        </div>
      )}
      <div className={`p-3 border-t text-[11px] flex items-center gap-1.5 ${dark ? "border-slate-800 text-slate-600" : "border-slate-200 text-slate-400"}`}>
        <Keyboard size={13} /> <span>⌘Enter generate · ⌘K settings</span>
      </div>
    </div>
  );

  return (
    <>
      <div className={`hidden md:flex md:flex-col shrink-0 transition-all duration-200 ${collapsed ? "w-0 overflow-hidden" : "w-[264px]"}`}>{panel}</div>
      <AnimatePresence>
        {mobileOpen && (
          <>
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => setMobileOpen(false)} className="fixed inset-0 bg-black/50 z-40 md:hidden" />
            <motion.div initial={{ x: -280 }} animate={{ x: 0 }} exit={{ x: -280 }} transition={{ type: "tween", duration: 0.2 }} className="fixed inset-y-0 left-0 w-[280px] z-50 md:hidden">
              {panel}
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </>
  );
}

function HistoryItem({ game, dark, active, onSelect, onToggleFavorite, onDelete }) {
  return (
    <div
      onClick={() => onSelect(game)}
      className={`group flex items-center gap-2 rounded-lg px-2.5 py-2 cursor-pointer border transition-colors
        ${active
          ? (dark ? "bg-violet-600/15 border-violet-500/30" : "bg-violet-50 border-violet-200")
          : (dark ? "border-transparent hover:bg-slate-900" : "border-transparent hover:bg-slate-50")}`}
    >
      <div className={`w-7 h-7 rounded-md flex items-center justify-center shrink-0 ${dark ? "bg-slate-800" : "bg-slate-100"}`}>
        <CircleDot size={13} className="text-violet-400" />
      </div>
      <div className="min-w-0 flex-1">
        <p className={`text-[13px] font-medium truncate ${dark ? "text-slate-200" : "text-slate-800"}`}>{game.title}</p>
        <p className={`text-[11px] truncate ${dark ? "text-slate-500" : "text-slate-400"}`}>{game.kind} · {game.time}</p>
      </div>
      <button
        onClick={(e) => { e.stopPropagation(); onToggleFavorite(game.id); }}
        className={`opacity-0 group-hover:opacity-100 transition-opacity ${game.favorite ? "opacity-100" : ""}`}
      >
        <Star size={14} className={game.favorite ? "fill-amber-400 text-amber-400" : (dark ? "text-slate-600" : "text-slate-300")} />
      </button>
      <button onClick={(e) => { e.stopPropagation(); onDelete(game.id); }} className={`opacity-0 group-hover:opacity-100 transition-opacity ${dark ? "text-slate-600 hover:text-rose-400" : "text-slate-300 hover:text-rose-500"}`}>
        <Trash2 size={13} />
      </button>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  PROMPT COMPOSER                                                    */
/* ------------------------------------------------------------------ */

function PromptComposer({ dark, value, setValue, onGenerate, generating, error, compact, textareaRef, onStop }) {
  return (
    <div className="w-full">
      <div
        className={`relative rounded-2xl border transition-shadow
          ${error ? "border-rose-500/60" : dark ? "border-slate-700 focus-within:border-violet-500/60" : "border-slate-200 focus-within:border-violet-400"}
          ${dark ? "bg-slate-900/80" : "bg-white"} shadow-xl ${dark ? "shadow-black/30" : "shadow-slate-200/60"} backdrop-blur-md`}
      >
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => { if ((e.metaKey || e.ctrlKey) && e.key === "Enter") { e.preventDefault(); onGenerate(); } }}
          placeholder="I want a blue circle that collects stars while avoiding moving red enemies…"
          rows={compact ? 2 : 3}
          className={`w-full resize-none bg-transparent outline-none px-4 pt-4 pb-14 text-[14.5px] leading-relaxed ${dark ? "text-slate-100 placeholder-slate-500" : "text-slate-800 placeholder-slate-400"}`}
        />
        <div className="absolute left-3 bottom-3 flex items-center gap-1.5">
          {!compact && EXAMPLE_PROMPTS.slice(0, 1).map((p) => null)}
          <span className={`text-[11px] px-2 py-1 rounded-md ${dark ? "bg-slate-800 text-slate-500" : "bg-slate-100 text-slate-400"}`}>
            {value.length} chars
          </span>
        </div>
        <div className="absolute right-3 bottom-3 flex items-center gap-2">
          {generating && onStop && (
            <button
              onClick={onStop}
              className={`flex items-center gap-1.5 rounded-xl border text-[13px] font-medium px-3 py-2.5 transition-colors ${dark ? "border-slate-700 text-slate-300 hover:bg-slate-800" : "border-slate-200 text-slate-600 hover:bg-slate-100"}`}
            >
              <Square size={13} /> Stop
            </button>
          )}
          <button
            onClick={onGenerate}
            disabled={generating}
            className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 disabled:opacity-60 text-white text-[13.5px] font-medium px-4 py-2.5 shadow-lg shadow-violet-950/30 transition-all active:scale-[0.97]"
          >
            {generating ? <Loader2 size={15} className="animate-spin" /> : <Wand2 size={15} />}
            {generating ? "Generating…" : "Generate game"}
          </button>
        </div>
      </div>
      <AnimatePresence>
        {error && (
          <motion.p
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="mt-2 flex items-center gap-1.5 text-[12.5px] text-rose-400"
          >
            <AlertCircle size={13} /> {error}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  CODE PANEL                                                         */
/* ------------------------------------------------------------------ */

function CodePanel({ dark, code, streaming, thinking, thinkingStep, copied, onCopy }) {
  const scrollRef = useRef(null);
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [code]);

  const lines = code.split("\n");

  return (
    <div className={`flex flex-col h-full rounded-xl border overflow-hidden ${dark ? "bg-[#0d1117] border-slate-800" : "bg-white border-slate-200"}`}>
      <div className={`flex items-center justify-between px-4 py-2.5 border-b ${dark ? "border-slate-800 bg-slate-900/60" : "border-slate-100 bg-slate-50"}`}>
        <div className="flex items-center gap-2">
          <TerminalSquare size={14} className="text-violet-400" />
          <span className={`text-[12.5px] font-medium ${dark ? "text-slate-300" : "text-slate-600"}`}>game.html</span>
          {streaming && (
            <span className="flex items-center gap-1 text-[11px] text-lime-400">
              <span className="w-1.5 h-1.5 rounded-full bg-lime-400 animate-pulse" /> streaming
            </span>
          )}
        </div>
        <button
          onClick={onCopy}
          disabled={!code}
          className={`flex items-center gap-1.5 text-[12px] px-2.5 py-1 rounded-md border disabled:opacity-40 ${dark ? "border-slate-700 text-slate-400 hover:text-slate-100 hover:bg-slate-800" : "border-slate-200 text-slate-500 hover:text-slate-800 hover:bg-slate-100"}`}
        >
          {copied ? <Check size={13} className="text-lime-400" /> : <Copy size={13} />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>

      <div ref={scrollRef} className="flex-1 overflow-auto px-4 py-3 font-mono text-[12.5px] leading-relaxed" style={{ fontFamily: "'JetBrains Mono', monospace" }}>
        {thinking ? (
          <div className="space-y-2.5 pt-2">
            {THINKING_STEPS.map((step, i) => (
              <div key={step} className={`flex items-center gap-2 transition-opacity ${i <= thinkingStep ? "opacity-100" : "opacity-30"}`}>
                {i < thinkingStep ? (
                  <Check size={13} className="text-lime-400 shrink-0" />
                ) : i === thinkingStep ? (
                  <Loader2 size={13} className="animate-spin text-violet-400 shrink-0" />
                ) : (
                  <span className={`w-3.5 h-3.5 rounded-full border shrink-0 ${dark ? "border-slate-700" : "border-slate-300"}`} />
                )}
                <span className={dark ? "text-slate-400" : "text-slate-500"}>{step}</span>
              </div>
            ))}
          </div>
        ) : code ? (
          <table className="w-full border-collapse">
            <tbody>
              {lines.map((line, i) => (
                <tr key={i}>
                  <td className={`select-none text-right pr-4 align-top w-10 ${dark ? "text-slate-700" : "text-slate-300"}`}>{i + 1}</td>
                  <td className={`whitespace-pre-wrap break-all align-top ${dark ? "text-slate-300" : "text-slate-700"}`}>{line || " "}</td>
                </tr>
              ))}
              {streaming && (
                <tr>
                  <td></td>
                  <td><span className="inline-block w-2 h-4 bg-violet-400 animate-pulse align-middle" /></td>
                </tr>
              )}
            </tbody>
          </table>
        ) : (
          <div className={`flex flex-col items-center justify-center h-full text-center py-14 ${dark ? "text-slate-600" : "text-slate-400"}`}>
            <Code2 size={26} className="mb-3 opacity-60" />
            <p className="text-[13px]">Your generated code will stream in here.</p>
          </div>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  PREVIEW PANEL                                                      */
/* ------------------------------------------------------------------ */

function PreviewPanel({ dark, code, thinking, ready, onRestart }) {
  const [iframeKey, setIframeKey] = useState(0);
  const restart = () => { setIframeKey((k) => k + 1); onRestart && onRestart(); };

  return (
    <div className={`flex flex-col h-full rounded-xl border overflow-hidden ${dark ? "bg-slate-900/60 border-slate-800" : "bg-white border-slate-200"}`}>
      <div className={`flex items-center justify-between px-4 py-2.5 border-b ${dark ? "border-slate-800 bg-slate-900/60" : "border-slate-100 bg-slate-50"}`}>
        <div className="flex items-center gap-2">
          <Play size={14} className="text-lime-400" />
          <span className={`text-[12.5px] font-medium ${dark ? "text-slate-300" : "text-slate-600"}`}>Live preview</span>
        </div>
        <button
          onClick={restart}
          disabled={!ready}
          className={`flex items-center gap-1.5 text-[12px] px-2.5 py-1 rounded-md border disabled:opacity-40 ${dark ? "border-slate-700 text-slate-400 hover:text-slate-100 hover:bg-slate-800" : "border-slate-200 text-slate-500 hover:text-slate-800 hover:bg-slate-100"}`}
        >
          <RefreshCw size={12} /> Restart
        </button>
      </div>
      <div className={`flex-1 relative flex items-center justify-center ${dark ? "bg-[#0b0e14]" : "bg-slate-100"}`}>
        {ready ? (
          <iframe
            key={iframeKey}
            title="game-preview"
            srcDoc={code}
            sandbox="allow-scripts"
            className="w-full h-full border-0"
          />
        ) : thinking ? (
          <div className="flex flex-col items-center gap-3">
            <motion.div animate={{ rotate: 360 }} transition={{ duration: 1.4, repeat: Infinity, ease: "linear" }}>
              <Sparkles size={26} className="text-violet-400" />
            </motion.div>
            <p className={`text-[13px] ${dark ? "text-slate-500" : "text-slate-400"}`}>Building your world…</p>
          </div>
        ) : (
          <div className={`flex flex-col items-center text-center px-8 ${dark ? "text-slate-600" : "text-slate-400"}`}>
            <Gamepad2 size={30} className="mb-3 opacity-60" />
            <p className="text-[13px]">Describe a game and press generate — it'll come alive here.</p>
          </div>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  SETTINGS MODAL                                                     */
/* ------------------------------------------------------------------ */

function SettingsModal({ dark, open, onClose, animations, setAnimations, sound, setSound, model, setModel, onToggleTheme }) {
  if (!open) return null;
  return (
    <AnimatePresence>
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} className="fixed inset-0 bg-black/50 z-[90] flex items-center justify-center p-4">
        <motion.div
          initial={{ opacity: 0, scale: 0.94, y: 10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.96 }}
          onClick={(e) => e.stopPropagation()}
          className={`w-full max-w-md rounded-2xl border shadow-2xl overflow-hidden ${dark ? "bg-slate-900 border-slate-800" : "bg-white border-slate-200"}`}
        >
          <div className={`flex items-center justify-between px-5 py-4 border-b ${dark ? "border-slate-800" : "border-slate-100"}`}>
            <div className="flex items-center gap-2">
              <Settings size={16} className="text-violet-400" />
              <h3 className={`text-[15px] font-semibold ${dark ? "text-slate-100" : "text-slate-900"}`}>Settings</h3>
            </div>
            <button onClick={onClose} className={dark ? "text-slate-500 hover:text-slate-200" : "text-slate-400 hover:text-slate-700"}>
              <X size={18} />
            </button>
          </div>

          <div className="p-5 space-y-5">
            <div className="flex items-center justify-between">
              <div>
                <p className={`text-[13.5px] font-medium ${dark ? "text-slate-200" : "text-slate-800"}`}>Appearance</p>
                <p className={`text-[12px] ${dark ? "text-slate-500" : "text-slate-400"}`}>Switch between light and dark mode.</p>
              </div>
              <button onClick={onToggleTheme} className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-[12.5px] ${dark ? "border-slate-700 text-slate-300 hover:bg-slate-800" : "border-slate-200 text-slate-600 hover:bg-slate-50"}`}>
                {dark ? <Moon size={14} /> : <SunMedium size={14} />} {dark ? "Dark" : "Light"}
              </button>
            </div>

            <div className="flex items-center justify-between">
              <div>
                <p className={`text-[13.5px] font-medium ${dark ? "text-slate-200" : "text-slate-800"}`}>Interface animations</p>
                <p className={`text-[12px] ${dark ? "text-slate-500" : "text-slate-400"}`}>Motion effects across the app.</p>
              </div>
              <ToggleSwitch dark={dark} on={animations} onClick={() => setAnimations((v) => !v)} />
            </div>

            <div className="flex items-center justify-between">
              <div>
                <p className={`text-[13.5px] font-medium ${dark ? "text-slate-200" : "text-slate-800"}`}>Sound effects</p>
                <p className={`text-[12px] ${dark ? "text-slate-500" : "text-slate-400"}`}>Play a chime when generation completes.</p>
              </div>
              <ToggleSwitch dark={dark} on={sound} onClick={() => setSound((v) => !v)} />
            </div>

            <div>
              <p className={`text-[13.5px] font-medium mb-2 ${dark ? "text-slate-200" : "text-slate-800"}`}>Generation model</p>
              <div className="grid grid-cols-2 gap-2">
                {["LogicLand v1", "LogicLand v2 Turbo"].map((m) => (
                  <button
                    key={m}
                    onClick={() => setModel(m)}
                    className={`text-[12.5px] rounded-lg border px-3 py-2 text-left transition-colors
                      ${model === m
                        ? (dark ? "border-violet-500/50 bg-violet-600/15 text-violet-300" : "border-violet-300 bg-violet-50 text-violet-700")
                        : (dark ? "border-slate-800 text-slate-400 hover:bg-slate-800" : "border-slate-200 text-slate-500 hover:bg-slate-50")}`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </div>

            <div className={`rounded-lg border px-3 py-2.5 flex items-start gap-2 ${dark ? "border-slate-800 bg-slate-900/60" : "border-slate-100 bg-slate-50"}`}>
              <Keyboard size={14} className={`mt-0.5 shrink-0 ${dark ? "text-slate-500" : "text-slate-400"}`} />
              <div className={`text-[12px] leading-relaxed ${dark ? "text-slate-400" : "text-slate-500"}`}>
                <span className="font-medium">⌘/Ctrl + Enter</span> generate · <span className="font-medium">⌘/Ctrl + K</span> settings · <span className="font-medium">⌘/Ctrl + B</span> toggle sidebar · <span className="font-medium">Esc</span> close
              </div>
            </div>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}

function ToggleSwitch({ dark, on, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`w-10 h-6 rounded-full relative transition-colors ${on ? "bg-violet-600" : dark ? "bg-slate-700" : "bg-slate-300"}`}
    >
      <motion.span
        animate={{ x: on ? 18 : 2 }}
        transition={{ type: "spring", stiffness: 500, damping: 32 }}
        className="absolute top-1 w-4 h-4 rounded-full bg-white shadow"
      />
    </button>
  );
}

/* ------------------------------------------------------------------ */
/*  AUTH GATE — login / register, shown before the app is usable       */
/* ------------------------------------------------------------------ */

function SplashLoader({ dark }) {
  return (
    <div className={`w-full h-full min-h-[720px] flex items-center justify-center ${dark ? "bg-slate-950" : "bg-slate-50"}`}>
      <motion.div animate={{ rotate: 360 }} transition={{ duration: 1.1, repeat: Infinity, ease: "linear" }}>
        <Sparkles size={26} className="text-violet-400" />
      </motion.div>
    </div>
  );
}

function AuthGate({ dark, onAuthenticated, addToast }) {
  const [mode, setMode] = useState("login"); // login | register
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async () => {
    if (submitting) return; // guard against double-fire (click + Enter)
    setError("");
    if (!email.trim() || !password.trim() || (mode === "register" && !username.trim())) {
      setError("Fill in all fields to continue.");
      return;
    }
    setSubmitting(true);
    try {
      if (mode === "register") {
        await api.register({ email: email.trim(), username: username.trim(), password });
      }
      await api.login({ email: email.trim(), password });
      const profile = await api.me();
      addToast(`Welcome${profile.username ? `, ${profile.username}` : ""}!`, "success");
      onAuthenticated(profile);
    } catch (err) {
      console.error("LogicLand auth error:", err);
      setError(err.message || "Something went wrong. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={`relative w-full min-h-[720px] h-full flex items-center justify-center overflow-hidden ${dark ? "bg-slate-950 text-slate-100" : "bg-slate-50 text-slate-900"}`} style={{ fontFamily: "'Inter', ui-sans-serif, sans-serif" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');
      `}</style>
      <AnimatedBackground dark={dark} />

      <motion.div
        initial={false}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.35 }}
        className={`relative z-10 w-full max-w-sm mx-4 rounded-2xl border shadow-2xl p-6 ${dark ? "bg-slate-900/90 border-slate-800 backdrop-blur-md" : "bg-white/95 border-slate-200 backdrop-blur-md"}`}
      >
        <div className="flex justify-center mb-5">
          <Logo dark={dark} />
        </div>

        <div className={`flex rounded-lg border p-1 mb-5 ${dark ? "border-slate-800 bg-slate-950/60" : "border-slate-200 bg-slate-50"}`}>
          {["login", "register"].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => { setMode(m); setError(""); }}
              className={`flex-1 flex items-center justify-center gap-1.5 text-[13px] font-medium py-1.5 rounded-md capitalize transition-colors
                ${mode === m
                  ? (dark ? "bg-violet-600/25 text-violet-300" : "bg-white text-violet-700 shadow-sm")
                  : (dark ? "text-slate-500" : "text-slate-500")}`}
            >
              {m === "login" ? <LogIn size={13} /> : <UserPlus size={13} />} {m === "login" ? "Sign in" : "Sign up"}
            </button>
          ))}
        </div>

        <div className="space-y-3">
          {mode === "register" && (
            <div className={`flex items-center gap-2 rounded-lg border px-3 py-2 ${dark ? "bg-slate-950/60 border-slate-800" : "bg-white border-slate-200"}`}>
              <User size={14} className={dark ? "text-slate-500" : "text-slate-400"} />
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
                placeholder="Username"
                autoComplete="username"
                className={`bg-transparent outline-none text-[13.5px] w-full ${dark ? "text-slate-100 placeholder-slate-600" : "text-slate-800 placeholder-slate-400"}`}
              />
            </div>
          )}
          <div className={`flex items-center gap-2 rounded-lg border px-3 py-2 ${dark ? "bg-slate-950/60 border-slate-800" : "bg-white border-slate-200"}`}>
            <Mail size={14} className={dark ? "text-slate-500" : "text-slate-400"} />
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
              placeholder="Email"
              autoComplete="email"
              className={`bg-transparent outline-none text-[13.5px] w-full ${dark ? "text-slate-100 placeholder-slate-600" : "text-slate-800 placeholder-slate-400"}`}
            />
          </div>
          <div className={`flex items-center gap-2 rounded-lg border px-3 py-2 ${dark ? "bg-slate-950/60 border-slate-800" : "bg-white border-slate-200"}`}>
            <Lock size={14} className={dark ? "text-slate-500" : "text-slate-400"} />
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
              placeholder="Password"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              className={`bg-transparent outline-none text-[13.5px] w-full ${dark ? "text-slate-100 placeholder-slate-600" : "text-slate-800 placeholder-slate-400"}`}
            />
          </div>

          {error && (
            <p className="flex items-center gap-1.5 text-[12.5px] text-rose-400">
              <AlertCircle size={13} /> {error}
            </p>
          )}

          <button
            type="button"
            onClick={handleSubmit}
            disabled={submitting}
            className="w-full flex items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-500 hover:to-indigo-500 disabled:opacity-60 text-white text-[13.5px] font-medium py-2.5 shadow-lg shadow-violet-950/30 transition-all active:scale-[0.98]"
          >
            {submitting ? <Loader2 size={15} className="animate-spin" /> : mode === "login" ? <LogIn size={15} /> : <UserPlus size={15} />}
            {submitting ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </div>
      </motion.div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  MAIN APP                                                           */
/* ------------------------------------------------------------------ */

export default function App() {
  const [dark, setDark] = useState(true);
  const [authChecked, setAuthChecked] = useState(false);
  const [user, setUser] = useState(null);

  const [view, setView] = useState("landing"); // landing | workspace
  const [prompt, setPrompt] = useState("");
  const [promptError, setPromptError] = useState("");
  const [history, setHistory] = useState([]);
  const [activeGame, setActiveGame] = useState(null);
  const [code, setCode] = useState("");
  const [thinking, setThinking] = useState(false);
  const [thinkingStep, setThinkingStep] = useState(0);
  const [streaming, setStreaming] = useState(false);
  const [ready, setReady] = useState(false);
  const [copied, setCopied] = useState(false);
  const [toasts, setToasts] = useState([]);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [mobileTab, setMobileTab] = useState("code"); // code | preview
  const [animationsEnabled, setAnimationsEnabled] = useState(true);
  const [soundEnabled, setSoundEnabled] = useState(false);
  const [model, setModel] = useState("LogicLand v2 Turbo");

  const textareaRef = useRef(null);
  const thinkTimer = useRef(null);
  const abortControllerRef = useRef(null);

  const addToast = useCallback((message, type = "default") => {
    const id = Math.random().toString(36).slice(2);
    setToasts((t) => [...t, { id, message, type }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3800);
  }, []);

  // --- Auth bootstrap: validate any stored token on first load ---
  useEffect(() => {
    let cancelled = false;
    async function bootstrap() {
      if (!api.getToken()) {
        setAuthChecked(true);
        return;
      }
      try {
        const profile = await api.me();
        if (!cancelled) setUser(profile);
      } catch {
        api.logout();
      } finally {
        if (!cancelled) setAuthChecked(true);
      }
    }
    bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);

  // --- Load the signed-in user's game history from the backend ---
  const loadGames = useCallback(async () => {
    try {
      const res = await api.listGames({ limit: 50 });
      setHistory(
        res.items.map((g) => ({
          id: g.id,
          title: g.title,
          kind: g.kind,
          favorite: g.is_favorite,
          time: timeAgo(g.created_at),
        }))
      );
    } catch (err) {
      addToast(err.message || "Couldn't load your game history.", "error");
    }
  }, [addToast]);

  useEffect(() => {
    if (user) loadGames();
  }, [user, loadGames]);

  const handleAuthenticated = (profile) => setUser(profile);

  const handleLogout = () => {
    api.logout();
    setUser(null);
    setHistory([]);
    setActiveGame(null);
    setView("landing");
    setPrompt("");
    setCode("");
    setReady(false);
    setMobileSidebarOpen(false);
  };

  const runGeneration = useCallback(
    async (rawPrompt) => {
      const trimmed = rawPrompt.trim();
      if (!trimmed) {
        setPromptError("Describe your game before generating.");
        addToast("Add a short description of your game first.", "error");
        return;
      }
      setPromptError("");
      setView("workspace");
      setReady(false);
      setCode("");
      setThinking(true);
      setThinkingStep(0);
      setStreaming(false);

      // Cosmetic local step animation while we wait on the network — the
      // real progress is driven by the backend's SSE events below; this
      // just keeps the code panel from looking frozen during the initial
      // round trip to Gemini.
      let step = 0;
      clearInterval(thinkTimer.current);
      thinkTimer.current = setInterval(() => {
        step = Math.min(step + 1, THINKING_STEPS.length - 1);
        setThinkingStep(step);
      }, 500);

      const controller = new AbortController();
      abortControllerRef.current = controller;
      let receivedAnyChunk = false;

      try {
        await api.generateGameStream(
          trimmed,
          {
            onThinking: () => setThinking(true),
            onChunk: (content) => {
              if (!receivedAnyChunk) {
                receivedAnyChunk = true;
                clearInterval(thinkTimer.current);
                setThinking(false);
                setStreaming(true);
              }
              setCode((prev) => prev + content);
            },
            onRetry: () => {
              receivedAnyChunk = false;
              setCode("");
              setStreaming(false);
              setThinking(true);
              setThinkingStep(0);
              addToast("First attempt needed a fix — regenerating…", "default");
            },
            onDone: (event) => {
              clearInterval(thinkTimer.current);
              setThinking(false);
              setStreaming(false);
              setReady(true);
              const newGame = {
                id: event.game_id,
                title: event.title,
                kind: event.kind,
                favorite: false,
                time: "Just now",
              };
              setHistory((h) => [newGame, ...h.filter((g) => g.id !== newGame.id)]);
              setActiveGame({ ...newGame, prompt: trimmed });
              addToast("Game generated — press restart to replay.", "success");
            },
            onError: (event) => {
              clearInterval(thinkTimer.current);
              setThinking(false);
              setStreaming(false);
              setReady(false);
              const message = event.message || "Something went wrong while generating your game.";
              setPromptError(message);
              addToast(message, "error");
            },
          },
          controller.signal
        );
      } catch (err) {
        clearInterval(thinkTimer.current);
        setThinking(false);
        setStreaming(false);
        if (err?.name !== "AbortError") {
          const message = err.message || "Network error — check your connection and try again.";
          setPromptError(message);
          addToast(message, "error");
        }
      } finally {
        abortControllerRef.current = null;
      }
    },
    [addToast]
  );

  const stopGeneration = () => {
    abortControllerRef.current?.abort();
    clearInterval(thinkTimer.current);
    setThinking(false);
    setStreaming(false);
    addToast("Generation stopped.", "default");
  };

  const handleSelectHistory = async (game) => {
    setActiveGame({ ...game });
    setView("workspace");
    setMobileSidebarOpen(false);
    setThinking(false);
    setStreaming(false);
    setReady(false);
    setCode("");
    try {
      const full = await api.getGame(game.id);
      setPrompt(full.prompt);
      setCode(full.html_code);
      setReady(true);
      setActiveGame({
        id: full.id,
        title: full.title,
        kind: full.kind,
        favorite: full.is_favorite,
        prompt: full.prompt,
        time: game.time,
      });
    } catch (err) {
      addToast(err.message || "Couldn't load that game.", "error");
    }
  };

  const handleNewGame = () => {
    abortControllerRef.current?.abort();
    setView("landing");
    setPrompt("");
    setPromptError("");
    setReady(false);
    setCode("");
    setThinking(false);
    setStreaming(false);
    setActiveGame(null);
    setMobileSidebarOpen(false);
  };

  const toggleFavorite = async (id) => {
    const target = history.find((g) => g.id === id) || (activeGame?.id === id ? activeGame : null);
    const isFav = target ? target.favorite : false;
    setHistory((h) => h.map((g) => (g.id === id ? { ...g, favorite: !isFav } : g)));
    if (activeGame?.id === id) setActiveGame((g) => ({ ...g, favorite: !isFav }));
    try {
      if (isFav) await api.removeFavorite(id);
      else await api.addFavorite(id);
    } catch (err) {
      setHistory((h) => h.map((g) => (g.id === id ? { ...g, favorite: isFav } : g)));
      if (activeGame?.id === id) setActiveGame((g) => ({ ...g, favorite: isFav }));
      addToast(err.message || "Couldn't update favorite.", "error");
    }
  };

  const deleteGame = async (id) => {
    try {
      await api.deleteGame(id);
      setHistory((h) => h.filter((g) => g.id !== id));
      if (activeGame?.id === id) handleNewGame();
      addToast("Game removed from history.", "default");
    } catch (err) {
      addToast(err.message || "Couldn't delete that game.", "error");
    }
  };

  const handleCopy = () => {
    if (!code) return;
    navigator.clipboard?.writeText(code).catch(() => {});
    setCopied(true);
    addToast("Code copied to clipboard.", "success");
    setTimeout(() => setCopied(false), 1800);
  };

  // Keyboard shortcuts
  useEffect(() => {
    function handler(e) {
      const mod = e.metaKey || e.ctrlKey;
      if (mod && e.key === "Enter") {
        e.preventDefault();
        runGeneration(prompt);
      } else if (mod && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSettingsOpen((v) => !v);
      } else if (mod && e.key.toLowerCase() === "b") {
        e.preventDefault();
        setSidebarCollapsed((v) => !v);
      } else if (e.key === "Escape") {
        setSettingsOpen(false);
        setMobileSidebarOpen(false);
      }
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [prompt, runGeneration]);

  useEffect(
    () => () => {
      clearInterval(thinkTimer.current);
      abortControllerRef.current?.abort();
    },
    []
  );

  const bgClass = dark ? "bg-slate-950" : "bg-slate-50";
  const textClass = dark ? "text-slate-100" : "text-slate-900";

  if (!authChecked) return <SplashLoader dark={dark} />;
  if (!user) return <AuthGate dark={dark} onAuthenticated={handleAuthenticated} addToast={addToast} />;

  return (
    <div className={`relative w-full min-h-[720px] h-full ${bgClass} ${textClass} overflow-hidden`} style={{ fontFamily: "'Inter', ui-sans-serif, sans-serif" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
      `}</style>

      <AnimatedBackground dark={dark} />
      <Toasts toasts={toasts} dark={dark} />
      <SettingsModal
        dark={dark} open={settingsOpen} onClose={() => setSettingsOpen(false)}
        animations={animationsEnabled} setAnimations={setAnimationsEnabled}
        sound={soundEnabled} setSound={setSoundEnabled}
        model={model} setModel={setModel}
        onToggleTheme={() => setDark((d) => !d)}
      />

      <div className="relative z-10 flex h-full min-h-[720px]">
        {view === "workspace" && (
          <Sidebar
            dark={dark} history={history} activeId={activeGame?.id} onSelect={handleSelectHistory}
            onNew={handleNewGame} onToggleFavorite={toggleFavorite} onDelete={deleteGame}
            mobileOpen={mobileSidebarOpen} setMobileOpen={setMobileSidebarOpen}
            collapsed={sidebarCollapsed} search={search} setSearch={setSearch}
            user={user} onLogout={handleLogout}
          />
        )}

        <div className="flex-1 flex flex-col min-w-0">
          {/* TOP BAR */}
          <div className={`flex items-center justify-between px-4 md:px-6 py-3.5 border-b shrink-0 ${dark ? "border-slate-900" : "border-slate-200"}`}>
            <div className="flex items-center gap-3">
              {view === "workspace" ? (
                <>
                  <button onClick={() => setMobileSidebarOpen(true)} className="md:hidden">
                    <Menu size={20} className={dark ? "text-slate-300" : "text-slate-600"} />
                  </button>
                  <button onClick={() => setSidebarCollapsed((v) => !v)} className={`hidden md:flex ${dark ? "text-slate-400 hover:text-slate-100" : "text-slate-500 hover:text-slate-900"}`}>
                    {sidebarCollapsed ? <PanelLeft size={18} /> : <PanelLeftClose size={18} />}
                  </button>
                  <button onClick={handleNewGame} className={`flex items-center gap-1.5 text-[13px] font-medium ${dark ? "text-slate-300 hover:text-white" : "text-slate-600 hover:text-slate-900"}`}>
                    <ArrowLeft size={15} /> Home
                  </button>
                  {activeGame && (
                    <span className={`hidden sm:inline-block text-[13px] pl-3 ml-1 border-l truncate max-w-[220px] ${dark ? "border-slate-800 text-slate-400" : "border-slate-200 text-slate-500"}`}>
                      {activeGame.title}
                    </span>
                  )}
                </>
              ) : (
                <Logo dark={dark} />
              )}
            </div>

            <div className="flex items-center gap-2">
              {view === "landing" && (
                <button
                  onClick={handleLogout}
                  title="Log out"
                  className={`flex items-center gap-1.5 text-[12.5px] font-medium px-2.5 py-1.5 rounded-lg ${dark ? "text-slate-400 hover:text-rose-400 hover:bg-slate-900" : "text-slate-500 hover:text-rose-500 hover:bg-slate-100"}`}
                >
                  <LogOut size={14} /> <span className="hidden sm:inline">{user.username}</span>
                </button>
              )}
              {view === "workspace" && activeGame && (
                <IconButton dark={dark} title="Favorite this game" active={activeGame.favorite} onClick={() => toggleFavorite(activeGame.id)}>
                  <Heart size={16} className={activeGame.favorite ? "fill-rose-400 text-rose-400" : ""} />
                </IconButton>
              )}
              <IconButton dark={dark} title="Settings (⌘K)" onClick={() => setSettingsOpen(true)}>
                <Settings size={16} />
              </IconButton>
              <IconButton dark={dark} title="Toggle theme" onClick={() => setDark((d) => !d)}>
                {dark ? <SunMedium size={16} /> : <Moon size={16} />}
              </IconButton>
            </div>
          </div>

          {/* CONTENT */}
          {view === "landing" ? (
            <LandingView
              dark={dark} prompt={prompt} setPrompt={setPrompt} promptError={promptError}
              onGenerate={() => runGeneration(prompt)} textareaRef={textareaRef}
              onExample={(p) => { setPrompt(p); setPromptError(""); }}
            />
          ) : (
            <WorkspaceView
              dark={dark} code={code} thinking={thinking} thinkingStep={thinkingStep}
              streaming={streaming} ready={ready} copied={copied} onCopy={handleCopy}
              mobileTab={mobileTab} setMobileTab={setMobileTab}
              prompt={prompt} setPrompt={setPrompt} promptError={promptError}
              onGenerate={() => runGeneration(prompt)} onStop={stopGeneration}
              textareaRef={textareaRef}
            />
          )}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  LANDING VIEW                                                       */
/* ------------------------------------------------------------------ */

function LandingView({ dark, prompt, setPrompt, promptError, onGenerate, textareaRef, onExample }) {
  return (
    <div className="flex-1 overflow-y-auto">
      <div className="max-w-3xl mx-auto px-5 md:px-6 pt-14 md:pt-20 pb-16 text-center">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 mb-6 text-[12px] font-medium ${dark ? "border-slate-800 bg-slate-900/60 text-violet-300" : "border-violet-200 bg-violet-50 text-violet-600"}`}>
          <Sparkles size={12} /> Describe it. Watch it play.
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55, delay: 0.05 }}
          className="text-[38px] sm:text-[48px] md:text-[58px] font-semibold tracking-tight leading-[1.05]"
          style={{ fontFamily: "'Space Grotesk', sans-serif" }}
        >
          Turn plain English into
          <br />
          <span className="bg-gradient-to-r from-violet-400 via-indigo-400 to-lime-300 bg-clip-text text-transparent">playable mini-games</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.12 }}
          className={`mt-5 text-[15.5px] md:text-[17px] max-w-xl mx-auto ${dark ? "text-slate-400" : "text-slate-500"}`}
        >
          Describe the game you're imagining and LogicLand writes the code and renders it live, right in your browser.
        </motion.p>

        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.18 }} className="mt-10 text-left">
          <PromptComposer dark={dark} value={prompt} setValue={setPrompt} onGenerate={onGenerate} generating={false} error={promptError} textareaRef={textareaRef} />
        </motion.div>

        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.5, delay: 0.28 }} className="mt-4 flex flex-wrap items-center justify-center gap-2">
          {EXAMPLE_PROMPTS.map((p) => (
            <button
              key={p}
              onClick={() => onExample(p)}
              className={`text-[12.5px] px-3 py-1.5 rounded-full border transition-colors ${dark ? "border-slate-800 text-slate-400 hover:text-slate-100 hover:bg-slate-900" : "border-slate-200 text-slate-500 hover:text-slate-800 hover:bg-slate-100"}`}
            >
              {p.length > 46 ? p.slice(0, 46) + "…" : p}
            </button>
          ))}
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.34 }} className="mt-16 grid sm:grid-cols-3 gap-4 text-left">
          {[
            { icon: Zap, title: "Instant generation", body: "Watch your game's code stream in real time, entity by entity." },
            { icon: MonitorSmartphone, title: "Sandboxed preview", body: "Every game runs safely in an isolated iframe beside the code." },
            { icon: History, title: "Full history", body: "Revisit, favorite, and remix anything you've built before." },
          ].map(({ icon: Icon, title, body }) => (
            <div key={title} className={`rounded-xl border p-4 ${dark ? "border-slate-800 bg-slate-900/50" : "border-slate-200 bg-white"}`}>
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center mb-3 ${dark ? "bg-violet-600/15 text-violet-300" : "bg-violet-50 text-violet-600"}`}>
                <Icon size={16} />
              </div>
              <p className={`text-[13.5px] font-semibold mb-1 ${dark ? "text-slate-200" : "text-slate-800"}`}>{title}</p>
              <p className={`text-[12.5px] leading-relaxed ${dark ? "text-slate-500" : "text-slate-500"}`}>{body}</p>
            </div>
          ))}
        </motion.div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  WORKSPACE VIEW                                                     */
/* ------------------------------------------------------------------ */

function WorkspaceView({ dark, code, thinking, thinkingStep, streaming, ready, copied, onCopy, mobileTab, setMobileTab, prompt, setPrompt, promptError, onGenerate, onStop, textareaRef }) {
  return (
    <div className="flex-1 flex flex-col min-h-0">
      <div className={`px-4 md:px-6 pt-4 pb-3 border-b shrink-0 ${dark ? "border-slate-900" : "border-slate-200"}`}>
        <PromptComposer dark={dark} value={prompt} setValue={setPrompt} onGenerate={onGenerate} onStop={onStop} generating={thinking || streaming} error={promptError} compact textareaRef={textareaRef} />
      </div>

      <div className="md:hidden flex items-center gap-2 px-4 pt-3">
        {["code", "preview"].map((tab) => (
          <button
            key={tab}
            onClick={() => setMobileTab(tab)}
            className={`flex-1 text-[13px] font-medium py-2 rounded-lg border capitalize
              ${mobileTab === tab
                ? (dark ? "bg-violet-600/20 border-violet-500/40 text-violet-300" : "bg-violet-50 border-violet-200 text-violet-700")
                : (dark ? "border-slate-800 text-slate-400" : "border-slate-200 text-slate-500")}`}
          >
            {tab}
          </button>
        ))}
      </div>

      <div className="flex-1 min-h-0 p-4 md:p-6">
        <div className="hidden md:grid grid-cols-2 gap-4 h-full">
          <CodePanel dark={dark} code={code} streaming={streaming} thinking={thinking} thinkingStep={thinkingStep} copied={copied} onCopy={onCopy} />
          <PreviewPanel dark={dark} code={code} thinking={thinking} ready={ready} />
        </div>
        <div className="md:hidden h-full">
          {mobileTab === "code" ? (
            <CodePanel dark={dark} code={code} streaming={streaming} thinking={thinking} thinkingStep={thinkingStep} copied={copied} onCopy={onCopy} />
          ) : (
            <PreviewPanel dark={dark} code={code} thinking={thinking} ready={ready} />
          )}
        </div>
      </div>
    </div>
  );
}
