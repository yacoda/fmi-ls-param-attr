#include "config.h"
#include "model.h"


void setStartValues(ModelInstance *comp) {
    M(h)     = 1.0;
    M(der_h) = 0;
    M(q_in)  = 0;
    M(q_out) = 0;
    M(A)     = 2.0;
    M(c)     = 0.4;
    M(h_b)   = 0.5;
    M(h_t)   = 3.0;
}

Status calculateValues(ModelInstance *comp) {

    M(q_out) = M(c) * (M(h) - M(h_b));
    M(der_h) = (M(q_in) - M(q_out)) / M(A);

    // attributes that depend on parameters
    M(h_range)   = M(h_t) - M(h_b);          // nominal of h
    M(q_out_max) = M(c) * (M(h_t) - M(h_b)); // max of q_out

    return OK;
}

Status getFloat64(ModelInstance* comp, ValueReference vr, double values[], size_t nValues, size_t* index) {

    ASSERT_NVALUES(1);

    calculateValues(comp);

    switch (vr) {
        case vr_time:      values[(*index)++] = comp->time;   return OK;
        case vr_h:         values[(*index)++] = M(h);         return OK;
        case vr_der_h:     values[(*index)++] = M(der_h);     return OK;
        case vr_q_in:      values[(*index)++] = M(q_in);      return OK;
        case vr_q_out:     values[(*index)++] = M(q_out);     return OK;
        case vr_A:         values[(*index)++] = M(A);         return OK;
        case vr_c:         values[(*index)++] = M(c);         return OK;
        case vr_h_b:       values[(*index)++] = M(h_b);       return OK;
        case vr_h_t:       values[(*index)++] = M(h_t);       return OK;
        case vr_h_range:   values[(*index)++] = M(h_range);   return OK;
        case vr_q_out_max: values[(*index)++] = M(q_out_max); return OK;
        default:
            logError(comp, "Get Float64 is not allowed for value reference %u.", vr);
            return Error;
    }
}

Status setFloat64(ModelInstance* comp, ValueReference vr, const double values[], size_t nValues, size_t* index) {

    ASSERT_NVALUES(1);

    switch (vr) {
        case vr_h:    M(h)    = values[(*index)++]; return OK;
        case vr_q_in: M(q_in) = values[(*index)++]; return OK;
        case vr_A:    M(A)    = values[(*index)++]; return OK;
        case vr_c:    M(c)    = values[(*index)++]; return OK;
        case vr_h_b:  M(h_b)  = values[(*index)++]; return OK;
        case vr_h_t:  M(h_t)  = values[(*index)++]; return OK;
        default:
            logError(comp, "Set Float64 is not allowed for value reference %u.", vr);
            return Error;
    }
}

size_t getNumberOfContinuousStates(ModelInstance* comp) {
    UNUSED(comp);
    return 1;
}

Status getContinuousStates(ModelInstance *comp, double x[], size_t nx) {
    UNUSED(nx);
    x[0] = M(h);
    return OK;
}

Status setContinuousStates(ModelInstance *comp, const double x[], size_t nx) {
    UNUSED(nx);
    M(h) = x[0];
    calculateValues(comp);
    return OK;
}

Status getDerivatives(ModelInstance *comp, double dx[], size_t nx) {
    UNUSED(nx);
    calculateValues(comp);
    dx[0] = M(der_h);
    return OK;
}

Status getNominalsOfContinuousStates(ModelInstance *comp, double nominals[], size_t nx) {
    UNUSED(nx);
    calculateValues(comp);
    nominals[0] = M(h_range);
    return OK;
}

Status eventUpdate(ModelInstance *comp) {

    comp->valuesOfContinuousStatesChanged   = false;
    comp->nominalsOfContinuousStatesChanged = false;
    comp->terminateSimulation               = false;
    comp->nextEventTimeDefined              = false;

    return OK;
}
