plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

// The version is NeoAPRS's own (neoaprs/__init__.py); 0.40.0 is versionCode 40000.
val neoVersion: String = Regex("""^VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"""", RegexOption.MULTILINE)
    .find(rootDir.resolve("../../neoaprs/__init__.py").readText())!!.groupValues[1]
val neoCode: Int = neoVersion.split(".").map { it.toInt() }.let { (a, b, c) -> a * 1_000_000 + b * 1_000 + c }

// The release key comes from the environment (the release workflow's secrets); without it the
// release APK is signed with the debug key of the machine that builds it.
val keyStore: String? = System.getenv("NEOAPRS_ANDROID_KEYSTORE")?.takeIf { it.isNotEmpty() }

// build-wheels writes the wheels and the list of what to install here.
val pythonDir = layout.projectDirectory.dir("build/python")

android {
    namespace = "eu.oh2gba.neoaprs"
    compileSdk = 36

    defaultConfig {
        applicationId = "eu.oh2gba.neoaprs"
        minSdk = 26
        targetSdk = 36
        versionCode = neoCode
        versionName = neoVersion
        ndk {
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
        // the pretend TNC on the machine that runs the emulator (debug builds only)
        buildConfigField("int", "PRETEND_PORT", "8111")
        buildConfigField("boolean", "PRETEND_DOOR", "false")
    }

    signingConfigs {
        if (keyStore != null) {
            create("release") {
                storeFile = file(keyStore)
                storePassword = System.getenv("NEOAPRS_ANDROID_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("NEOAPRS_ANDROID_KEY_ALIAS")
                keyPassword = System.getenv("NEOAPRS_ANDROID_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        getByName("debug") {
            buildConfigField("boolean", "PRETEND_DOOR", "true")
        }
        getByName("release") {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release") ?: signingConfigs.getByName("debug")
        }
    }

    buildFeatures {
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

chaquopy {
    defaultConfig {
        version = "3.13"
        pip {
            // every wheel is there; cryptography, which neoaprs names, is left out on purpose
            options("--no-index", "--no-deps", "--find-links", pythonDir.dir("wheels").asFile.absolutePath)
            install("-r", pythonDir.file("requirements.txt").asFile.absolutePath)
        }
        // the page, the data tables and the samples are read from files
        extractPackages("neoaprs")
        System.getenv("NEOAPRS_ANDROID_BUILD_PYTHON")?.takeIf { it.isNotEmpty() }?.let { buildPython(it) }
    }
}
