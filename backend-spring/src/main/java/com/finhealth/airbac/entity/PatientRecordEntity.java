package com.finhealth.airbac.entity;

import jakarta.persistence.*;

@Entity
@Table(name = "patient_records")
public class PatientRecordEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "patient_code", nullable = false, unique = true, length = 32)
    private String patientCode;

    @Column(name = "full_name", nullable = false, length = 128)
    private String fullName;

    @Column(nullable = false)
    private String diagnosis;

    @Column(nullable = false, length = 64)
    private String ward;

    @Column(name = "sensitivity_level", nullable = false, length = 32)
    private String sensitivityLevel;

    public PatientRecordEntity() {}

    public PatientRecordEntity(String patientCode, String fullName, String diagnosis, String ward, String sensitivityLevel) {
        this.patientCode = patientCode;
        this.fullName = fullName;
        this.diagnosis = diagnosis;
        this.ward = ward;
        this.sensitivityLevel = sensitivityLevel;
    }

    public Long getId() { return id; }
    public String getPatientCode() { return patientCode; }
    public String getFullName() { return fullName; }
    public String getDiagnosis() { return diagnosis; }
    public String getWard() { return ward; }
    public String getSensitivityLevel() { return sensitivityLevel; }
}
