"use client";

import { useState } from "react";

import {
  BrainCircuit,
  PanelLeftClose,
  SquarePen,
  LogOut,
  MoreHorizontal,
  Pencil,
  Trash2,
  Search,
  Loader2,
} from "lucide-react";

import { useAuth } from "@/context/AuthContext";
import type { Conversation } from "@/types/chat";

interface SidebarProps {
  conversations: Conversation[];
  activeId: string | null;
  loading: boolean;
  historyLoading: boolean;
  historyError: string | null;
  onClose: () => void;
  onNewChat: () => void;
  onSelect: (id: string) => Promise<void>;
  onRename: (id: string, title: string) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
  onRefresh: () => Promise<void>;
}

export default function Sidebar({
  conversations,
  activeId,
  loading,
  historyLoading,
  historyError,
  onClose,
  onNewChat,
  onSelect,
  onRename,
  onDelete,
  onRefresh,
}: SidebarProps) {
  const { user, logout } = useAuth();

  const [search, setSearch] = useState("");

  const [menuId, setMenuId] =
    useState<string | null>(null);

  const disabled = loading || historyLoading;

  const filteredConversations = conversations.filter(
    (conversation) =>
      conversation.title
        .toLowerCase()
        .includes(search.toLowerCase())
  );

  return (
    <aside className="flex h-full w-64 shrink-0 flex-col bg-sidebar p-3">

      {/* Header */}
      <div className="flex items-center justify-between px-2 py-3">
        <BrainCircuit size={26} />

        <button
          onClick={onClose}
          title="Close sidebar"
          className="rounded-lg p-2 text-muted hover:bg-surface"
        >
          <PanelLeftClose size={20} />
        </button>
      </div>

      {/* New chat */}
      <button
        onClick={() => {
          setMenuId(null);
          onNewChat();
        }}
        disabled={disabled}
        className="mt-3 flex items-center gap-3 rounded-lg px-3 py-3 text-sm hover:bg-surface disabled:opacity-50"
      >
        <SquarePen size={19} />
        New chat
      </button>

      {/* Search */}
      <div className="mt-2 flex items-center gap-3 rounded-lg px-3 py-3">
        <Search size={18} className="shrink-0 text-muted" />

        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search chats"
          className="min-w-0 w-full bg-transparent text-sm outline-none placeholder:text-muted"
        />
      </div>

      {/* Conversation history */}
      <div className="mt-5 min-h-0 flex-1 overflow-y-auto">

        <p className="mb-3 px-3 text-xs font-medium text-muted">
          Recent chats
        </p>

        {historyLoading && (
          <div className="flex justify-center py-4">
            <Loader2
              size={18}
              className="animate-spin text-muted"
            />
          </div>
        )}

        {historyError && (
          <div className="px-3 py-2 text-xs text-red-400">
            {historyError}

            <button
              disabled={disabled}
              onClick={onRefresh}
              className="mt-2 block underline"
            >
              Retry
            </button>
          </div>
        )}

        {!historyLoading &&
          filteredConversations.length === 0 && (
            <p className="px-3 text-xs text-muted">
              {search
                ? "No matching chats."
                : "No conversations yet."}
            </p>
          )}

        {filteredConversations.map((conversation) => (
          <div
            key={conversation.id}
            className={`group relative mb-1 rounded-lg ${
              activeId === conversation.id
                ? "bg-surface"
                : "hover:bg-surface"
            }`}
          >
            <div className="flex items-center">

              <button
                disabled={disabled}
                onClick={() => {
                  setMenuId(null);
                  void onSelect(conversation.id);
                }}
                title={conversation.title}
                className="min-w-0 flex-1 truncate px-3 py-3 text-left text-sm"
              >
                {conversation.title}
              </button>

              <button
                disabled={disabled}
                title="Conversation options"
                onClick={() =>
                  setMenuId(
                    menuId === conversation.id
                      ? null
                      : conversation.id
                  )
                }
                className="mr-1 rounded-md p-2 text-muted hover:text-white"
              >
                <MoreHorizontal size={17} />
              </button>

            </div>

            {/* Options menu */}
            {menuId === conversation.id && (
              <div className="absolute right-2 top-10 z-30 w-36 rounded-xl border border-border bg-surface p-1 shadow-xl">

                <button
                  disabled={disabled}
                  onClick={() => {
                    const title = window.prompt(
                      "Rename conversation",
                      conversation.title
                    );

                    setMenuId(null);

                    if (title?.trim()) {
                      void onRename(
                        conversation.id,
                        title.trim()
                      );
                    }
                  }}
                  className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm hover:bg-neutral-700"
                >
                  <Pencil size={15} />
                  Rename
                </button>

                <button
                  disabled={disabled}
                  onClick={() => {
                    setMenuId(null);

                    if (
                      window.confirm(
                        "Delete this conversation permanently?"
                      )
                    ) {
                      void onDelete(conversation.id);
                    }
                  }}
                  className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-red-400 hover:bg-neutral-700"
                >
                  <Trash2 size={15} />
                  Delete
                </button>

              </div>
            )}
          </div>
        ))}
      </div>

      {/* User profile */}
      <div className="mt-auto border-t border-border pt-3">
        <div className="flex items-center gap-3 rounded-xl p-2">

          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-neutral-700">
            {user?.name?.charAt(0).toUpperCase() || "U"}
          </div>

          <div className="min-w-0 flex-1">
            <p className="truncate text-sm">
              {user?.name}
            </p>

            <p className="truncate text-xs text-muted">
              {user?.email}
            </p>
          </div>

          <button
            title="Logout"
            onClick={async () => {
              try {
                await logout();
              } catch {
                alert("Logout failed.");
              }
            }}
            className="rounded-lg p-2 hover:bg-surface"
          >
            <LogOut size={17} />
          </button>

        </div>
      </div>
    </aside>
  );
}