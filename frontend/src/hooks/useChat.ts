"use client";

import { useEffect, useRef, useState } from "react";
import { chatService } from "@/services/chat.service";
import { conversationService } from "@/services/conversation.service";
import { useAuth } from "@/context/AuthContext";
import { attachmentService } from "@/services/attachment_service";
import { useExecution } from "@/hooks/useExecution";

import axios from "axios";

import type {
  Message,
  Conversation,
  ChatResponse,
} from "@/types/chat";

import type { StreamEvent } from "@/types/stream";


export function useChat() {

  const { user } = useAuth();

  const storageKey = `cortexai:active-chat:${user?.id}`;

  const execution = useExecution();

  const [messages, setMessages] = useState<Message[]>([]);

  const [activeDocumentId, setActiveDocumentId] =
    useState<string | null>(null);

  const [processingStatus, setProcessingStatus] =
    useState<string | null>(null);

  const [conversations, setConversations] =
    useState<Conversation[]>([]);

  const [conversationId, setConversationId] =
    useState<string | null>(null);

  const [loading, setLoading] = useState(false);

  const [historyLoading, setHistoryLoading] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const [historyError, setHistoryError] =
    useState<string | null>(null);

  const [pendingWorkflow, setPendingWorkflow] =
    useState<ChatResponse | null>(null);

  const busy = useRef(false);

  const activeConversationRef =
    useRef<string | null>(null);


  function workflowKey(id: string) {
    return `cortexai:workflow:${user?.id}:${id}`;
  }


  function rememberConversation(id: string) {

    activeConversationRef.current = id;

    setConversationId(id);

    localStorage.setItem(storageKey, id);
  }


  function isPending(response: ChatResponse) {

    return (
      response.status === "awaiting_approval" ||
      response.status === "interrupted"
    );
  }


  async function restoreWorkflow(id: string) {

    setPendingWorkflow(null);

    const workflowId = localStorage.getItem(
      workflowKey(id)
    );

    if (!workflowId) return;

    try {

      const workflow = await chatService.getWorkflow(
        id,
        workflowId
      );

      if (isPending(workflow)) {

        setPendingWorkflow(workflow);

      } else {

        localStorage.removeItem(workflowKey(id));
      }

    } catch (err) {

      if (
        axios.isAxiosError(err) &&
        err.response?.status === 404
      ) {

        localStorage.removeItem(workflowKey(id));

        return;
      }

      throw err;
    }
  }


  // Receive live SSE events.
  function handleStreamEvent(event: StreamEvent) {

    execution.handleEvent(event);

    const { data } = event;

    if (
      event.event === "conversation_ready" &&
      data.conversation_id
    ) {

      rememberConversation(data.conversation_id);
    }

    if (
      event.event === "workflow_started" &&
      data.workflow_id &&
      data.conversation_id
    ) {

      rememberConversation(data.conversation_id);

      localStorage.setItem(
        workflowKey(data.conversation_id),
        data.workflow_id
      );
    }
  }


  function handleWorkflowResult(response: ChatResponse) {

    rememberConversation(response.conversation_id);

    if (isPending(response)) {

      setPendingWorkflow(response);

      if (response.workflow_id) {

        localStorage.setItem(
          workflowKey(response.conversation_id),
          response.workflow_id
        );
      }

      return;
    }

    setPendingWorkflow(null);

    localStorage.removeItem(
      workflowKey(response.conversation_id)
    );

    if (response.reply) {

      setMessages((previous) => [
        ...previous,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: response.reply,
          sources: response.sources,
        },
      ]);
    }
  }


  function getErrorMessage(err: unknown) {

    if (axios.isAxiosError(err)) {

      const detail = err.response?.data?.detail;

      if (typeof detail === "string") {
        return detail;
      }
    }

    if (err instanceof Error) {

      if (err.name === "AbortError") {
        return "Execution stopped. Checking workflow state.";
      }

      return err.message;
    }

    return "Something went wrong.";
  }


  async function fetchConversations() {

    try {

      const data = await conversationService.getAll();

      setConversations(data);
      setHistoryError(null);

    } catch {

      setHistoryError(
        "Failed to load conversation history."
      );
    }
  }


  // Reload persisted messages and recover workflow state.
  async function recoverConversation() {

    const id = activeConversationRef.current;

    if (!id) return;

    try {

      const data = await conversationService.getById(id);

      setMessages(data.messages);

      await restoreWorkflow(id);

    } catch {

      setHistoryError(
        "Could not recover conversation state. Reopen the conversation."
      );
    }
  }


  // Restore active conversation on page load.
  useEffect(() => {

    if (!user?.id) return;

    let cancelled = false;

    async function initialize() {

      busy.current = true;

      setHistoryLoading(true);

      try {

        const data = await conversationService.getAll();

        if (cancelled) return;

        setConversations(data);
        setHistoryError(null);

        const savedId = localStorage.getItem(storageKey);

        if (
          savedId &&
          data.some((conversation) => conversation.id === savedId)
        ) {

          const conversation =
            await conversationService.getById(savedId);

          if (cancelled) return;

          setMessages(conversation.messages);

          rememberConversation(conversation.id);

          await restoreWorkflow(conversation.id);

        } else {

          localStorage.removeItem(storageKey);
        }

      } catch {

        if (!cancelled) {

          setHistoryError(
            "Failed to restore chat history."
          );
        }

      } finally {

        if (!cancelled) {

          busy.current = false;

          setHistoryLoading(false);
        }
      }
    }

    void initialize();

    return () => {

      cancelled = true;

      execution.stopExecution();
    };

  }, [user?.id, storageKey]);


  // Open existing conversation.
  async function openConversation(id: string) {

    if (busy.current) return;

    busy.current = true;

    setHistoryLoading(true);
    setError(null);

    execution.clearExecution();

    try {

      const data = await conversationService.getById(id);

      setActiveDocumentId(null);

      setMessages(data.messages);

      rememberConversation(data.id);

      await restoreWorkflow(data.id);

    } catch {

      setHistoryError("Failed to open conversation.");

    } finally {

      busy.current = false;

      setHistoryLoading(false);
    }
  }


  // Send a new message.
  async function sendMessage(
    content: string,
    file?: File
  ) {

    const text = content.trim();

    if (
      !text ||
      busy.current ||
      pendingWorkflow
    ) return;

    busy.current = true;

    setLoading(true);
    setError(null);

    execution.clearExecution();

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: file
        ? `📎 ${file.name}\n\n${text}`
        : text,
    };

    setMessages((previous) => [
      ...previous,
      userMessage,
    ]);

    try {

      // CASE 1: Image attachment.
      if (file && file.type.startsWith("image/")) {

        setProcessingStatus("Analyzing image...");

        const response = await attachmentService.askImage(
          file,
          text,
          conversationId ?? undefined
        );

        rememberConversation(response.conversation_id);

        setActiveDocumentId(null);

        setMessages((previous) => [
          ...previous,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: response.answer,
            sources: [],
          },
        ]);

      } else {

        // CASE 2: PDF attachment or normal chat.
        let documentId = activeDocumentId;

        if (file) {

          setProcessingStatus(
            "Uploading and indexing PDF..."
          );

          const uploaded =
            await attachmentService.uploadDocument(file);

          if (uploaded.status !== "indexed") {

            throw new Error("Document indexing failed.");
          }

          documentId = uploaded.document_id;

          setActiveDocumentId(documentId);
        }

        setProcessingStatus(
          documentId
            ? "Searching document..."
            : "Processing request..."
        );

        const signal = execution.startExecution();

        const response =
          await chatService.sendMessageStream(
            {
              message: text,
              conversation_id: conversationId ?? undefined,
              document_id: documentId ?? undefined,
            },
            handleStreamEvent,
            signal
          );

        handleWorkflowResult(response);
      }

      await fetchConversations();

    } catch (err) {

      setError(getErrorMessage(err));

      await recoverConversation();

      await fetchConversations();

    } finally {

      execution.finishExecution();

      busy.current = false;

      setLoading(false);
      setProcessingStatus(null);
    }
  }


  // Approve, reject or resume workflow.
  async function decideWorkflow(
    approved?: boolean
  ) {

    if (
      busy.current ||
      !pendingWorkflow?.workflow_id
    ) return;

    busy.current = true;

    setLoading(true);
    setError(null);

    setProcessingStatus(
      approved === false
        ? "Rejecting workflow..."
        : "Executing workflow..."
    );

    const signal = execution.startExecution();

    try {

      const response =
        await chatService.resumeWorkflowStream(
          pendingWorkflow.conversation_id,
          pendingWorkflow.workflow_id,
          approved,
          handleStreamEvent,
          signal
        );

      handleWorkflowResult(response);

      await fetchConversations();

    } catch (err) {

      setError(getErrorMessage(err));

      await recoverConversation();

      await fetchConversations();

    } finally {

      execution.finishExecution();

      busy.current = false;

      setLoading(false);
      setProcessingStatus(null);
    }
  }


  // Stop the active streaming request.
  function stopExecution() {

    execution.stopExecution();

    setProcessingStatus("Stopping execution...");
  }


  // Start new conversation.
  function newChat() {

    if (busy.current) return;

    execution.clearExecution();

    activeConversationRef.current = null;

    setActiveDocumentId(null);
    setMessages([]);
    setConversationId(null);
    setError(null);
    setPendingWorkflow(null);

    localStorage.removeItem(storageKey);
  }


  // Rename conversation.
  async function renameConversation(
    id: string,
    title: string
  ) {

    if (busy.current || !title.trim()) return;

    busy.current = true;

    setHistoryLoading(true);

    try {

      await conversationService.rename(
        id,
        title.trim()
      );

      await fetchConversations();

    } catch {

      setHistoryError(
        "Failed to rename conversation."
      );

    } finally {

      busy.current = false;

      setHistoryLoading(false);
    }
  }


  // Delete conversation.
  async function deleteConversation(id: string) {

    if (busy.current) return;

    busy.current = true;

    setHistoryLoading(true);

    try {

      await conversationService.delete(id);

      setConversations((previous) =>
        previous.filter(
          (conversation) => conversation.id !== id
        )
      );

      localStorage.removeItem(workflowKey(id));

      if (conversationId === id) {

        execution.clearExecution();

        activeConversationRef.current = null;

        setMessages([]);
        setConversationId(null);
        setActiveDocumentId(null);
        setError(null);
        setPendingWorkflow(null);

        localStorage.removeItem(storageKey);
      }

    } catch {

      setHistoryError(
        "Failed to delete conversation."
      );

    } finally {

      busy.current = false;

      setHistoryLoading(false);
    }
  }


  return {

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
    pendingWorkflow,
    decideWorkflow,
    processingStatus,

    executionEvents: execution.events,
    streamingAnswer: execution.streamingAnswer,
    isStreaming: execution.isStreaming,
    stopExecution,

    clearDocument: () => setActiveDocumentId(null),
  };
}