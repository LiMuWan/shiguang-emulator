package javax.wireless.messaging;

/** JSR 120 type declarations for offline MIDlets. No messaging transport. */
public interface Message {
    String getAddress();
    void setAddress(String address);
    java.util.Date getTimestamp();
}
