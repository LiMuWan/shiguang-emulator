package javax.wireless.messaging;

/** Type signatures only. The host registers no SMS protocol or billing provider. */
public interface MessageConnection extends javax.microedition.io.Connection {
    String TEXT_MESSAGE = "text";
    String BINARY_MESSAGE = "binary";
    Message newMessage(String type);
    Message newMessage(String type, String address);
    void send(Message message) throws java.io.IOException;
    Message receive() throws java.io.IOException;
    int numberOfSegments(Message message);
    void setMessageListener(MessageListener listener) throws java.io.IOException;
}
