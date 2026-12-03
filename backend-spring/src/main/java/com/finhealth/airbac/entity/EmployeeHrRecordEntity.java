package com.finhealth.airbac.entity;

import jakarta.persistence.*;

@Entity
@Table(name = "employee_hr_records")
public class EmployeeHrRecordEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "emp_code", nullable = false, unique = true, length = 32)
    private String empCode;

    @Column(name = "full_name", nullable = false, length = 128)
    private String fullName;

    @Column(name = "salary_band", nullable = false, length = 32)
    private String salaryBand;

    @Column(nullable = false, length = 64)
    private String department;

    @Column(name = "review_note", nullable = false)
    private String reviewNote;

    public EmployeeHrRecordEntity() {}

    public EmployeeHrRecordEntity(String empCode, String fullName, String salaryBand, String department, String reviewNote) {
        this.empCode = empCode;
        this.fullName = fullName;
        this.salaryBand = salaryBand;
        this.department = department;
        this.reviewNote = reviewNote;
    }

    public Long getId() { return id; }
    public String getEmpCode() { return empCode; }
    public String getFullName() { return fullName; }
    public String getSalaryBand() { return salaryBand; }
    public String getDepartment() { return department; }
    public String getReviewNote() { return reviewNote; }
}
