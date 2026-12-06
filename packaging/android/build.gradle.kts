// The Android app: a thin shell (packaging/android/app) around the same Python program and page as
// every other system. Chaquopy carries Python 3.13 and installs the wheels build-wheels makes.
plugins {
    id("com.android.application") version "9.5.3" apply false
    id("com.chaquo.python") version "17.2.0" apply false
}
