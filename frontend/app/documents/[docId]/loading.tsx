export default function DocumentDetailLoading() {
  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col bg-[var(--bg-primary)]">
      {/* Top bar skeleton */}
      <div className="flex-shrink-0 px-8 py-4 border-b border-white/[0.04] bg-[var(--bg-primary)] z-10">
        <div className="flex items-center gap-5">
          <div className="w-8 h-8 rounded-xl animate-shimmer" />
          <div className="space-y-1.5">
            <div className="w-48 h-4 rounded-sm animate-shimmer" />
            <div className="w-24 h-3 rounded-sm animate-shimmer" />
          </div>
        </div>
      </div>

      {/* Two-panel skeleton */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left panel */}
        <div className="w-[40%] bg-white/[0.01] border-r border-white/[0.04] p-8 space-y-4">
          <div className="w-48 h-5 rounded-sm animate-shimmer" />
          <div className="w-full h-2 rounded-sm animate-shimmer opacity-50" />
          <div className="space-y-3 pt-6">
            {[1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className="h-8 rounded-lg animate-shimmer opacity-60"
                style={{ marginLeft: `${(i % 3) * 20}px` }}
              />
            ))}
          </div>
        </div>

        {/* Right panel */}
        <div className="w-[60%] bg-[var(--bg-primary)] p-8 space-y-4">
          <div className="w-36 h-5 rounded-sm animate-shimmer" />
          <div className="w-64 h-2 rounded-sm animate-shimmer opacity-50" />
          <div className="flex-1" />
          <div className="mt-auto pt-20">
            <div className="w-full h-12 rounded-2xl animate-shimmer" />
          </div>
        </div>
      </div>
    </div>
  )
}
