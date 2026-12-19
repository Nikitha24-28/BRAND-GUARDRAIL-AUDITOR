export function InfoTooltip({ text }: { text: string }) {
  return (
    <span className="relative inline-flex items-center group ml-1 align-middle">
      <span
        tabIndex={0}
        className="inline-flex items-center justify-center w-4 h-4 rounded-full bg-slate-200 text-slate-600 text-[10px] font-bold cursor-help"
        aria-label={text}
      >
        i
      </span>
      <span className="pointer-events-none opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity absolute bottom-full left-1/2 -translate-x-1/2 mb-1.5 w-56 p-2 rounded bg-slate-900 text-white text-xs font-normal shadow-lg z-20">
        {text}
      </span>
    </span>
  );
}
