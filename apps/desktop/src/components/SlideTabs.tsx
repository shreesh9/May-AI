import { motion } from "framer-motion";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { playSfx, primeSfx } from "../lib/sfx";

export type SlideTabItem<T extends string = string> = {
  id: T;
  label: string;
};

type CursorPosition = {
  left: number;
  width: number;
  opacity: number;
};

interface SlideTabsProps<T extends string> {
  tabs: SlideTabItem<T>[];
  activeId: T | null;
  onSelect: (id: T) => void;
  muted?: boolean;
}

/**
 * Adapted 21st.dev SlideTabs: pill navigation with spring sliding cursor
 * that settles on the active tab or hides smoothly when no sheet is open.
 */
export function SlideTabs<T extends string>({
  tabs,
  activeId,
  onSelect,
  muted = false,
}: SlideTabsProps<T>) {
  const listRef = useRef<HTMLUListElement>(null);
  const tabRefs = useRef<Array<HTMLLIElement | null>>([]);
  const [position, setPosition] = useState<CursorPosition>({
    left: 0,
    width: 0,
    opacity: 0,
  });

  const activeIndex = activeId ? tabs.findIndex((t) => t.id === activeId) : -1;

  const measure = useCallback((index: number) => {
    if (index < 0) {
      setPosition((prev) => ({ ...prev, opacity: 0 }));
      return;
    }
    const tab = tabRefs.current[index];
    if (!tab) return;
    setPosition({ left: tab.offsetLeft, width: tab.offsetWidth, opacity: 1 });
  }, []);

  useLayoutEffect(() => {
    measure(activeIndex);
  }, [activeIndex, measure]);

  useEffect(() => {
    const relayout = () => measure(activeIndex);
    window.addEventListener("resize", relayout);
    const observer = new ResizeObserver(relayout);
    if (listRef.current) observer.observe(listRef.current);
    return () => {
      window.removeEventListener("resize", relayout);
      observer.disconnect();
    };
  }, [activeIndex, measure]);

  return (
    <nav className="slide-tabs" aria-label="HUD Panels">
      <ul
        ref={listRef}
        className="slide-tabs-list"
        onMouseLeave={() => measure(activeIndex)}
      >
        {tabs.map((tab, index) => {
          const isActive = activeId === tab.id;
          return (
            <li
              key={tab.id}
              ref={(el) => {
                tabRefs.current[index] = el;
              }}
              className="slide-tab"
              onMouseEnter={() => {
                measure(index);
                playSfx("hover", muted);
              }}
            >
              <button
                type="button"
                className={`slide-tab-btn${isActive ? " is-active" : ""}`}
                onClick={() => {
                  primeSfx();
                  playSfx("click", muted);
                  onSelect(tab.id);
                }}
              >
                {tab.label}
              </button>
            </li>
          );
        })}

        <motion.li
          aria-hidden="true"
          className="slide-cursor"
          animate={position}
          transition={{ type: "spring", stiffness: 420, damping: 34, mass: 0.6 }}
        />
      </ul>
    </nav>
  );
}
