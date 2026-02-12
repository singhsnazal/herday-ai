import React, { useState } from "react";
import { View, Button, Text, StyleSheet, ActivityIndicator } from "react-native";
import { Audio } from "expo-av";
import axios from "axios";

export default function App() {
  const [recording, setRecording] = useState(null);
  const [response, setResponse] = useState("");
  const [transcript, setTranscript] = useState("");
  const [loading, setLoading] = useState(false);

  const BASE_URL = "http://YOUR-IP:8000";

  async function startRecording() {
    await Audio.requestPermissionsAsync();
    await Audio.setAudioModeAsync({ allowsRecordingIOS: true });
    const { recording } = await Audio.Recording.createAsync(Audio.RecordingOptionsPresets.HIGH_QUALITY);
    setRecording(recording);
  }

  async function stopRecording() {
    await recording.stopAndUnloadAsync();
    const uri = recording.getURI();
    setRecording(null);
    sendToBackend(uri);
  }

  async function sendToBackend(uri) {
    setLoading(true);

    const formData = new FormData();
    formData.append("audio", { uri, name: "recording.m4a", type: "audio/m4a" });

    const res = await axios.post(`${BASE_URL}/reflect`, formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });

    setTranscript(res.data.transcript);
    setResponse(res.data.ai_response);
    setLoading(false);
  }

  async function getWeeklySummary() {
    setLoading(true);
    const res = await axios.get(`${BASE_URL}/weekly-summary`);
    setResponse(res.data.weekly_summary);
    setLoading(false);
  }

  return (
    <View style={styles.container}>
      <Text style={styles.title}>HerDay AI 💜</Text>

      <Button
        title={recording ? "Stop & Reflect" : "Talk About Your Day"}
        onPress={recording ? stopRecording : startRecording}
      />

      <Button title="See Weekly Summary" onPress={getWeeklySummary} />

      {loading && <ActivityIndicator size="large" color="#6a5acd" />}

      <Text style={styles.transcript}>{transcript}</Text>
      <Text style={styles.response}>{response}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: "center", alignItems: "center", padding: 20 },
  title: { fontSize: 24, marginBottom: 20 },
  transcript: { marginTop: 20, fontStyle: "italic", textAlign: "center" },
  response: { marginTop: 20, fontSize: 16, textAlign: "center" },
});
