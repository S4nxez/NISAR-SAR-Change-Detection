package com.riverlifeline.pipeline.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.riverlifeline.pipeline.domain.model.area.Method;
import org.junit.jupiter.api.Test;

class Sentinel1MethodTest {

    private static Method.Sentinel1Method withLandMinFraction(Double fraction) {
        return new Method.Sentinel1Method(4, 30, -18, -16.0, -16, 10.0, null, fraction);
    }

    @Test
    void theLandMinFractionIsAShareOfTheAreaPixel() {
        assertThat(withLandMinFraction(0.5).landMinFraction()).isEqualTo(0.5);
        assertThat(withLandMinFraction(1.0).landMinFraction()).isEqualTo(1.0);
        assertThat(withLandMinFraction(null).landMinFraction()).isNull();
        assertThatThrownBy(() -> withLandMinFraction(0.0)).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> withLandMinFraction(1.5)).isInstanceOf(IllegalArgumentException.class);
    }
}
