# Include in the module vendor's Android 13 product. This is not a stand-alone lunch product.
K21_PATH := $(call my-dir)
PRODUCT_COPY_FILES += \
    $(K21_PATH)/k21-keypad.kl:$(TARGET_COPY_OUT_VENDOR)/usr/keylayout/k21-keypad.kl
PRODUCT_PACKAGES += K21Home
# The vendor panel and default density need verification on the actual 480 x 640 display.
PRODUCT_VENDOR_PROPERTIES += ro.sf.lcd_density=240
