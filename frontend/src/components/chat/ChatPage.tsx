"use client";

import { useEffect, useRef, useState } from "react";

import {
  BrainCircuit,
  PanelLeftOpen,
  Loader2,
  Square,
} from "lucide-react";
import Link from "next/link";
import { Layers } from "lucide-react";

import Sidebar from "@/components/sidebar/Sidebar";
import ChatInput from "@/components/chat/ChatInput";
import ChatMessage from "@/components/chat/ChatMessage";
import WorkflowApproval from "@/components/chat/WorkflowApproval";
import ExecutionTimeline from "@/components/chat/ExecutionTimeline";

import { useChat } from "@/hooks/useChat";


export default function ChatPage() {

  const [sidebarOpen, setSidebarOpen] = useState(true);

  const {
    messages,
    conversations,
    conversationId,
    loading,
    historyLoading,
    error,
    historyError,

    sendMessage,
    newChat,
    openConversation,
    renameConversation,
    deleteConversation,
    fetchConversations,

    activeDocumentId,
    processingStatus,
    pendingWorkflow,
    decideWorkflow,
    clearDocument,

    executionEvents,
    streamingAnswer,
    isStreaming,
    stopExecution,

  } = useChat();

  const bottomRef = useRef<HTMLDivElement>(null);


  useEffect(() => {

    bottomRef.current?.scrollIntoView({
      behavior: isStreaming ? "instant" : "smooth",
    });

  }, [
    messages,
    loading,
    error,
    pendingWorkflow,
    executionEvents,
    streamingAnswer,
    isStreaming,
  ]);


  return (

    <main className="flex h-dvh overflow-hidden bg-background">

      {/* Sidebar */}

      {sidebarOpen && (

        <div className="fixed inset-y-0 left-0 z-20 md:relative">

          <Sidebar
            conversations={conversations}
            activeId={conversationId}
            loading={loading}
            historyLoading={historyLoading}
            historyError={historyError}
            onClose={() => setSidebarOpen(false)}
            onNewChat={newChat}
            onSelect={openConversation}
            onRename={renameConversation}
            onDelete={deleteConversation}
            onRefresh={fetchConversations}
          />

        </div>

      )}

      {/* Mobile sidebar overlay */}

      {sidebarOpen && (

        <div
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-10 bg-black/50 md:hidden"
        />

      )}


      <section className="flex min-w-0 flex-1 flex-col">

        {/* Header */}

        <header className="flex h-16 shrink-0 items-center gap-3 px-5">

          {!sidebarOpen && (

            <button
              onClick={() => setSidebarOpen(true)}
              title="Open sidebar"
              className="rounded-lg p-2 hover:bg-surface"
            >
              <PanelLeftOpen size={21} />
            </button>

          )}

         <h1 className="text-xl font-medium">
  CortexAI
</h1>

<div className="ml-auto flex items-center gap-4">

  {isStreaming && (
    <div className="flex items-center gap-2 text-xs text-muted">
      <span className="h-2 w-2 animate-pulse rounded-full bg-green-500" />
      Agent running
    </div>
  )}

  <Link
    href="/tasks"
    className="flex items-center gap-2 rounded-lg border border-neutral-500/30 px-3 py-2 text-sm transition hover:bg-surface"
  >
    <Layers size={17} />
    <span className="hidden sm:inline">
      Background Tasks
    </span>
  </Link>

</div>

        </header>


        {/* Loading history */}

        {historyLoading ? (

          <div className="flex flex-1 items-center justify-center">

            <Loader2
              size={28}
              className="animate-spin text-muted"
            />

          </div>

        ) : messages.length === 0 && !loading && !pendingWorkflow && !error ? (

          /* Empty chat screen */

          <div className="flex flex-1 flex-col items-center justify-center px-5">

            <BrainCircuit
              size={48}
              className="mb-6"
            />

            <h2 className="mb-10 text-center text-3xl font-medium">
              What can I help you with?
            </h2>

            <ChatInput
              onSend={sendMessage}
              loading={loading}
            />

          </div>

        ) : (

          <>

            {/* Chat messages */}

            <div className="min-h-0 flex-1 overflow-y-auto">

              <div className="mx-auto flex max-w-3xl flex-col gap-8 px-5 py-8">

                {messages.map((message) => (

                  <ChatMessage
                    key={message.id}
                    message={message}
                  />

                ))}


                {/* Live agent execution timeline */}

                {executionEvents.length > 0 && (

                  <ExecutionTimeline
                    events={executionEvents}
                    isStreaming={isStreaming}
                  />

                )}


                {/* Human approval */}

                {pendingWorkflow && !loading && (

                  <WorkflowApproval
                    workflow={pendingWorkflow}
                    loading={loading}
                    onDecision={decideWorkflow}
                  />

                )}


                {/* Streaming assistant answer */}

                {isStreaming && streamingAnswer && (

                  <div>

                    <ChatMessage
                      message={{
                        id: "streaming-answer",
                        role: "assistant",
                        content: streamingAnswer,
                        sources: [],
                      }}
                    />

                    <span className="ml-10 inline-block h-4 w-1.5 animate-pulse rounded-sm bg-accent" />

                  </div>

                )}


                {/* Processing status */}

                {loading &&
                  !streamingAnswer &&
                  executionEvents.length === 0 && (

                    <div className="flex items-center gap-3 text-sm text-muted">

                      <Loader2
                        size={19}
                        className="animate-spin"
                      />

                      {processingStatus || "Thinking..."}

                    </div>

                )}


                {/* Error message */}

                {error && (

                  <div className="rounded-lg border border-red-900 bg-red-950/30 p-3 text-sm text-red-400">

                    {error}

                  </div>

                )}

                <div ref={bottomRef} />

              </div>

            </div>


            {/* Input area */}

            <div className="shrink-0 px-5 pb-4 pt-2">

              {/* Stop execution button */}

              {isStreaming && (

                <div className="mx-auto mb-3 flex max-w-3xl justify-center">

                  <button
                    onClick={stopExecution}
                    className="flex items-center gap-2 rounded-full border border-neutral-500/40 px-4 py-2 text-sm transition hover:bg-neutral-500/10"
                  >

                    <Square
                      size={13}
                      fill="currentColor"
                    />

                    Stop generating

                  </button>

                </div>

              )}


              {/* Active document context */}

              {activeDocumentId && (

                <div className="mx-auto mb-2 flex w-full max-w-3xl items-center justify-between px-5 text-xs">

                  <span className="text-accent">

                    📄 Document context active

                  </span>

                  <button
                    disabled={loading}
                    onClick={clearDocument}
                    className="text-muted hover:text-foreground disabled:opacity-50"
                  >

                    Remove document context

                  </button>

                </div>

              )}


              <ChatInput
                onSend={sendMessage}
                loading={
                  loading ||
                  historyLoading ||
                  Boolean(pendingWorkflow)
                }
              />

            </div>

          </>

        )}

      </section>

    </main>
  );
}