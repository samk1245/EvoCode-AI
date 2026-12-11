import React, { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { X } from 'lucide-react';
import { useTheme } from '../../contexts/ThemeContext';

interface TiltCard3DProps {
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
  active?: boolean;
  glowColor?: string;
}

/**
 * Interactive 3D perspective card with subtle pointer-driven tilt, lift, and light sheen.
 * Respects reduced-motion and adapts cleanly to touch devices.
 */
export const TiltCard3D: React.FC<TiltCard3DProps> = ({
  children,
  className = '',
  onClick,
  active = false,
  glowColor = 'rgba(52, 211, 153, 0.18)',
}) => {
  const cardRef = useRef<HTMLDivElement>(null);
  const { reducedMotion } = useTheme();
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, gx: 50, gy: 50, hovering: false });

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (reducedMotion || e.pointerType === 'touch' || !cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    const px = (e.clientX - rect.left) / rect.width;
    const py = (e.clientY - rect.top) / rect.height;
    const ry = (px - 0.5) * 9;
    const rx = -(py - 0.5) * 9;
    setTilt({ rx, ry, gx: px * 100, gy: py * 100, hovering: true });
  };

  const resetTilt = () => {
    setTilt({ rx: 0, ry: 0, gx: 50, gy: 50, hovering: false });
  };

  return (
    <motion.div
      ref={cardRef}
      onClick={onClick}
      onPointerMove={handlePointerMove}
      onPointerLeave={resetTilt}
      whileTap={reducedMotion ? undefined : { scale: 0.985 }}
      animate={
        reducedMotion
          ? undefined
          : {
              rotateX: tilt.rx,
              rotateY: tilt.ry,
              y: tilt.hovering || active ? -4 : 0,
            }
      }
      transition={{ type: 'spring', stiffness: 260, damping: 22, mass: 0.6 }}
      style={{ transformStyle: 'preserve-3d', perspective: 1000 }}
      className={`relative rounded-2xl glass-panel transition-shadow duration-300 ${
        active
          ? 'ring-1 ring-emerald-400/60 shadow-card-3d'
          : 'hover:shadow-card-3d hover:border-emerald-500/40'
      } ${onClick ? 'cursor-pointer' : ''} ${className}`}
    >
      {/* Dynamic pointer specular highlight */}
      {!reducedMotion && tilt.hovering && (
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 rounded-2xl opacity-75 transition-opacity"
          style={{
            background: `radial-gradient(360px circle at ${tilt.gx}% ${tilt.gy}%, ${glowColor}, transparent 60%)`,
          }}
        />
      )}
      <div className="relative z-10 h-full">{children}</div>
    </motion.div>
  );
};

export interface DeckItem {
  id: string;
}

interface ExpandableCardDeckProps<T extends DeckItem> {
  items: T[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  renderCard: (item: T, isSelected: boolean, isCompact: boolean) => React.ReactNode;
  renderExpanded: (item: T, close: () => void) => React.ReactNode;
  gridColsClass?: string;
}

/**
 * Interactive Card Opening & Selection System:
 * - Hover lifts cards in 3D space.
 * - Clicking a card smoothly slides it open into an elevated stage.
 * - Unselected cards gracefully glide aside into a compact side rail.
 */
export function ExpandableCardDeck<T extends DeckItem>({
  items,
  selectedId,
  onSelect,
  renderCard,
  renderExpanded,
  gridColsClass = 'grid-cols-1 md:grid-cols-2 xl:grid-cols-3',
}: ExpandableCardDeckProps<T>) {
  const { reducedMotion } = useTheme();
  const selectedItem = items.find((i) => i.id === selectedId) || null;

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && selectedId) onSelect(null);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [selectedId, onSelect]);

  if (!selectedItem) {
    return (
      <motion.div layout className={`grid ${gridColsClass} gap-4 perspective-stage`}>
        {items.map((item) => (
          <motion.div
            key={item.id}
            layout={!reducedMotion}
            layoutId={reducedMotion ? undefined : `deck-card-${item.id}`}
            transition={{ type: 'spring', stiffness: 280, damping: 28 }}
          >
            <TiltCard3D onClick={() => onSelect(item.id)} className="h-full p-5">
              {renderCard(item, false, false)}
            </TiltCard3D>
          </motion.div>
        ))}
      </motion.div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start perspective-stage">
      {/* Expanded Active Stage */}
      <motion.div
        layout={!reducedMotion}
        layoutId={reducedMotion ? undefined : `deck-card-${selectedItem.id}`}
        initial={reducedMotion ? undefined : { opacity: 0.85, rotateY: -3, scale: 0.98 }}
        animate={reducedMotion ? undefined : { opacity: 1, rotateY: 0, scale: 1 }}
        transition={{ type: 'spring', stiffness: 260, damping: 26 }}
        className="lg:col-span-8 xl:col-span-9 rounded-2xl glass-panel ring-1 ring-emerald-500/40 shadow-card-3d overflow-hidden"
      >
        <div className="flex items-center justify-end px-4 pt-3">
          <button
            type="button"
            onClick={() => onSelect(null)}
            aria-label="Close expanded card"
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-mono text-slate-500 dark:text-emerald-300/70 hover:text-emerald-600 dark:hover:text-emerald-300 hover:bg-emerald-500/10 transition-colors"
          >
            <span>Collapse</span>
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
        <div className="p-5 pt-2">{renderExpanded(selectedItem, () => onSelect(null))}</div>
      </motion.div>

      {/* Displaced Sibling Cards Side Rail */}
      <motion.div
        layout={!reducedMotion}
        className="lg:col-span-4 xl:col-span-3 flex lg:flex-col gap-2.5 overflow-x-auto lg:overflow-x-visible pb-2 lg:pb-0"
      >
        <AnimatePresence>
          {items.map((item) => {
            const isActive = item.id === selectedItem.id;
            return (
              <motion.div
                key={item.id}
                layout={!reducedMotion}
                initial={reducedMotion ? undefined : { opacity: 0, x: 16 }}
                animate={
                  reducedMotion
                    ? undefined
                    : {
                        opacity: isActive ? 1 : 0.72,
                        x: 0,
                        scale: isActive ? 1 : 0.97,
                      }
                }
                whileHover={reducedMotion ? undefined : { opacity: 1, x: -3 }}
                transition={{ type: 'spring', stiffness: 300, damping: 26 }}
                className="min-w-[210px] lg:min-w-0"
              >
                <button
                  type="button"
                  onClick={() => onSelect(item.id)}
                  className={`w-full text-left p-3.5 rounded-xl border transition-all ${
                    isActive
                      ? 'bg-emerald-500/12 border-emerald-500/50 shadow-sm'
                      : 'glass-panel hover:border-emerald-500/35'
                  }`}
                >
                  {renderCard(item, isActive, true)}
                </button>
              </motion.div>
            );
          })}
        </AnimatePresence>
      </motion.div>
    </div>
  );
}
